import json
from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.http import JsonResponse, HttpResponse, Http404
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST
from django.db import IntegrityError, OperationalError
from .models import Category, Product, StoreSettings, Order
from .forms import SignupForm, CheckoutForm
from .services import place_order, CheckoutError

def fail(code, status=400, **kwargs): return JsonResponse({"error":code, **kwargs},status=status)
def payload(request):
    try:
        data=json.loads(request.body)
        return data if isinstance(data,dict) else {}
    except (ValueError,UnicodeError): return {}
def translated(obj, field):
    return {lang:getattr(obj,f"{field}_{lang}") for lang in ("hy","ru","en")}
def product_data(p):
    return {"id":p.pk,"slug":p.slug,"name":translated(p,"name"),"description":translated(p,"description"),
        "category":p.category.slug,"price":p.price,"old_price":p.old_price,"stock":p.stock,
        "image":p.image.url if p.image else None,"gallery":[g.image.url for g in p.gallery.all()],"demo_image":p.demo_image,"featured":p.featured}

@ensure_csrf_cookie
def storefront(request):
    index=settings.FRONTEND_DIST/"index.html"
    if not index.exists():
        return HttpResponse("Frontend not built. Run npm install and npm run build in frontend/.",status=503)
    return HttpResponse(index.read_text(encoding="utf-8"))

@require_GET
@ensure_csrf_cookie
def catalog(request):
    config=StoreSettings.current()
    return JsonResponse({"categories":[{"id":c.slug,"name":translated(c,"name")} for c in Category.objects.filter(active=True)],
        "products":[product_data(p) for p in Product.objects.filter(active=True,category__active=True).select_related("category").prefetch_related("gallery")],
        "store":{"hero_image":config.hero_image.url if config.hero_image else None,"delivery_fee":config.delivery_fee,"delivery_area":translated(config,"delivery_area"),
            "pickup_address":config.pickup_address,"phone":config.phone,"email":config.email,
            "online_payment_enabled":config.online_payment_enabled}})

def user_data(user):
    return {"username":user.username,"email":user.email} if user.is_authenticated else None

@require_GET
@ensure_csrf_cookie
def session(request):
    return JsonResponse({"user":user_data(request.user)})

@require_POST
def signup(request):
    form=SignupForm(payload(request))
    if not form.is_valid(): return fail("signup_invalid", fields=form.errors.get_json_data())
    user=form.save()
    login(request,user)
    return JsonResponse({"user":user_data(user)},status=201)

@require_POST
def signin(request):
    data=payload(request)
    username=data.get("username","")
    password=data.get("password","")
    if not isinstance(username,str) or not isinstance(password,str): return fail("login_invalid",401)
    user=authenticate(request,username=username,password=password)
    if user is None: return fail("login_invalid",401)
    login(request,user)
    return JsonResponse({"user":user_data(user)})

@require_POST
def signout(request):
    logout(request)
    return JsonResponse({"user":None})

def order_data(o):
    return {"reference":o.reference,"token":str(o.token),"status":o.status,"payment":o.payment,
        "payment_state":o.payment_state,"payment_url":o.payment_url if o.payment_state=="unpaid" and o.status!="cancelled" else "",
        "fulfillment":o.fulfillment,"subtotal":o.subtotal,"delivery_fee":o.delivery_fee,"total":o.total,
        "created_at":o.created_at.isoformat(),
        "items":[{"name":{"en":i.name,"hy":i.name_hy or i.name,"ru":i.name_ru or i.name},"quantity":i.quantity,"unit_price":i.unit_price} for i in o.items.all()]}

@require_POST
def checkout(request):
    data=payload(request)
    form=CheckoutForm(data)
    if not form.is_valid(): return fail("checkout_invalid",fields=form.errors.get_json_data())
    items=data.get("items")
    if not isinstance(items,list) or not 1<=len(items)<=50:
        return fail("empty_cart")
    for item in items:
        if not isinstance(item,dict) or type(item.get("id")) is not int or type(item.get("quantity")) is not int or item["id"]<1 or not 1<=item["quantity"]<=20:
            return fail("invalid_quantity")
    if not request.session.session_key: request.session.create()
    try:
        order=place_order(data={**form.cleaned_data,"items":items},user=request.user,session_key=request.session.session_key)
    except CheckoutError as e: return fail(str(e),409)
    except (IntegrityError,OperationalError):
        return fail("retry_order",409)
    return JsonResponse(order_data(order),status=201)

@require_GET
def order_detail(request,token):
    # The random 128-bit token is a guest order capability; do not expose contact information.
    order=get_object_or_404(Order.objects.prefetch_related("items"),token=token)
    response=JsonResponse(order_data(order))
    response["Cache-Control"]="no-store"
    return response

@require_GET
def my_orders(request):
    if not request.user.is_authenticated: return fail("login_required",401)
    response=JsonResponse({"orders":[order_data(o) for o in Order.objects.filter(customer=request.user).prefetch_related("items")[:100]]})
    response["Cache-Control"]="no-store"
    return response
