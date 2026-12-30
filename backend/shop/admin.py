from django.contrib import admin
from django.contrib.auth.admin import UserAdmin, GroupAdmin
from django.contrib.auth.models import User, Group
from django.db.models import Sum
from django.utils.html import format_html
from django.utils import timezone
from datetime import timedelta
from .models import Category,Product,ProductImage,Order,OrderItem,StoreSettings
from .services import cancel_order

class FlowerAdminSite(admin.AdminSite):
    site_header="Grigoryans Flowers · Management"
    site_title="Grigoryans Flowers admin"
    index_title="Store overview"
    index_template="admin/store_index.html"
    def index(self,request,extra_context=None):
        last=timezone.now()-timedelta(days=30)
        orders=Order.objects.filter(created_at__gte=last)
        extra_context={**(extra_context or {}),
            "new_orders":Order.objects.filter(status=Order.Status.NEW).count(),
            "low_stock":Product.objects.filter(active=True,stock__lte=3).count(),
            "active_products":Product.objects.filter(active=True).count(),
            "paid_total":orders.filter(payment_state=Order.PaymentState.PAID).aggregate(s=Sum("total"))["s"] or 0,
            "recent_orders":Order.objects.all()[:8] if request.user.has_perm("shop.view_order") else []}
        if not request.user.has_perm("shop.view_order"): extra_context.update(new_orders=None,paid_total=None)
        if not request.user.has_perm("shop.view_product"): extra_context.update(low_stock=None,active_products=None)
        return super().index(request,extra_context)
admin_site=FlowerAdminSite(name="admin")
admin_site.register(User,UserAdmin)
admin_site.register(Group,GroupAdmin)

@admin.register(Category,site=admin_site)
class CategoryAdmin(admin.ModelAdmin):
    list_display=("name_en","name_hy","name_ru","position","active")
    list_editable=("position","active")
    search_fields=("name_en","name_hy","name_ru","slug")
    prepopulated_fields={"slug":("name_en",)}

class GalleryInline(admin.TabularInline):
    model=ProductImage
    extra=1

@admin.register(Product,site=admin_site)
class ProductAdmin(admin.ModelAdmin):
    inlines=[GalleryInline]
    list_display=("thumbnail","name_en","category","price","old_price","stock","featured","active")
    list_filter=("category","featured","active")
    list_editable=("price","stock","featured","active")
    search_fields=("name_en","name_hy","name_ru","slug")
    prepopulated_fields={"slug":("name_en",)}
    fieldsets=(
        ("Catalog",{"fields":("category","slug","active","featured")}),
        ("Armenian",{"fields":("name_hy","description_hy")}),
        ("Russian",{"fields":("name_ru","description_ru")}),
        ("English",{"fields":("name_en","description_en")}),
        ("Pricing and inventory",{"fields":("price","old_price","stock")}),
        ("Photography",{"fields":("image",)}))
    @admin.display(description="Photo")
    def thumbnail(self,obj):
        if obj.image: return format_html('<img src="{}" width="56" height="56" style="object-fit:cover;border-radius:7px">',obj.image.url)
        return "Demo" if obj.demo_image is not None else "—"

class ItemInline(admin.TabularInline):
    model=OrderItem
    fields=("product","name","name_hy","name_ru","quantity","unit_price","line_total")
    readonly_fields=fields
    extra=0
    can_delete=False
    def has_add_permission(self,request,obj=None): return False

@admin.register(Order,site=admin_site)
class OrderAdmin(admin.ModelAdmin):
    list_display=("reference","name","phone","status","fulfillment","payment","payment_state","total","created_at")
    list_filter=("status","payment_state","fulfillment","payment","created_at")
    search_fields=("name","phone","email","id")
    date_hierarchy="created_at"
    readonly_fields=("reference","token","customer","name","phone","email","recipient","fulfillment","address","note",
        "payment","subtotal","delivery_fee","total","created_at")
    fieldsets=(
        ("Order",{"fields":("reference","created_at","status","customer","token")}),
        ("Customer",{"fields":("name","phone","email","recipient")}),
        ("Fulfillment",{"fields":("fulfillment","address","note")}),
        ("Payment",{"fields":("payment","payment_state","payment_url","subtotal","delivery_fee","total")}))
    inlines=[ItemInline]
    actions=["cancel_and_restock"]
    def has_add_permission(self,request): return False
    def has_delete_permission(self,request,obj=None): return False
    @admin.action(description="Cancel selected orders & restore stock (refund paid orders first)")
    def cancel_and_restock(self,request,queryset):
        count=sum(cancel_order(pk) for pk in queryset.values_list("pk",flat=True))
        self.message_user(request,f"{count} order(s) cancelled and stock restored; completed, paid or already cancelled orders were skipped.")

@admin.register(StoreSettings,site=admin_site)
class SettingsAdmin(admin.ModelAdmin):
    list_display=("phone","email","delivery_fee","online_payment_enabled")
    def has_add_permission(self,request): return not StoreSettings.objects.exists() and super().has_add_permission(request)
    def has_delete_permission(self,request,obj=None): return False
