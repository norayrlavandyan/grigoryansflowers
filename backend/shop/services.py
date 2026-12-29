from django.db import transaction
from django.db.models import F
from .models import Product, Order, OrderItem, StoreSettings

class CheckoutError(Exception): pass

@transaction.atomic
def place_order(*, data, user, session_key):
    existing=Order.objects.filter(request_id=data["request_id"]).first()
    if existing:
        if (user.is_authenticated and existing.customer_id==user.pk) or existing.session_key==session_key:
            return existing
        raise CheckoutError("invalid_request")
    config=StoreSettings.current()
    if data["payment"]==Order.Payment.CARD and not config.online_payment_enabled:
        raise CheckoutError("card_unavailable")
    quantities={}
    for item in data["items"]:
        pid=item["id"]
        quantities[pid]=quantities.get(pid,0)+item["quantity"]
        if quantities[pid]>20: raise CheckoutError("invalid_quantity")
    products={p.pk:p for p in Product.objects.select_for_update().filter(pk__in=quantities).select_related("category").order_by("pk")}
    subtotal=0
    for pid, qty in quantities.items():
        p=products.get(pid)
        if not p or not p.active or not p.category.active or p.stock<qty:
            raise CheckoutError("out_of_stock")
        subtotal+=p.price*qty
    fee=config.delivery_fee if data["fulfillment"]==Order.Fulfillment.DELIVERY else 0
    order=Order.objects.create(request_id=data["request_id"],session_key=session_key,
        customer=user if user.is_authenticated else None,
        **{k:data[k] for k in ("name","phone","email","recipient","fulfillment","address","note","payment")},
        subtotal=subtotal, delivery_fee=fee,total=subtotal+fee)
    for pid, qty in quantities.items():
        p=products[pid]
        # Conditional update also protects stock on databases without row-level locks.
        if Product.objects.filter(pk=pid,stock__gte=qty).update(stock=F("stock")-qty)!=1:
            raise CheckoutError("out_of_stock")
        OrderItem.objects.create(order=order,product=p,name=p.name_en,name_hy=p.name_hy,name_ru=p.name_ru,quantity=qty,unit_price=p.price)
    return order

@transaction.atomic
def cancel_order(pk):
    order=Order.objects.select_for_update().get(pk=pk)
    if order.status in (Order.Status.CANCELLED,Order.Status.DELIVERED):
        return False
    if order.payment_state==Order.PaymentState.PAID:
        return False  # refund must be verified first
    for item in order.items.all():
        Product.objects.filter(pk=item.product_id).update(stock=F("stock")+item.quantity)
    Order.objects.filter(pk=pk).update(status=Order.Status.CANCELLED)
    return True
