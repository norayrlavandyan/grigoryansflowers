import uuid
from urllib.parse import urlparse
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

class Category(models.Model):
    slug = models.SlugField(unique=True)
    name_hy = models.CharField(max_length=120)
    name_ru = models.CharField(max_length=120)
    name_en = models.CharField(max_length=120)
    position = models.PositiveIntegerField(default=0)
    active = models.BooleanField(default=True)
    class Meta:
        ordering = ["position", "id"]
        verbose_name_plural = "Categories"
    def __str__(self): return self.name_en

def validate_photo(file):
    if file.size > 5 * 1024 * 1024:
        raise ValidationError("Image must be smaller than 5 MB.")
    if not file.name.lower().endswith((".jpg",".jpeg",".png",".webp")):
        raise ValidationError("Use JPEG, PNG or WebP.")

class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    slug = models.SlugField(unique=True)
    name_hy = models.CharField(max_length=160)
    name_ru = models.CharField(max_length=160)
    name_en = models.CharField(max_length=160)
    description_hy = models.TextField(blank=True)
    description_ru = models.TextField(blank=True)
    description_en = models.TextField(blank=True)
    price = models.PositiveIntegerField(help_text="AMD")
    old_price = models.PositiveIntegerField(null=True, blank=True, help_text="Optional original price, AMD")
    stock = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to="products/%Y/%m/", blank=True, validators=[validate_photo])
    demo_image = models.PositiveSmallIntegerField(null=True, blank=True, editable=False)
    featured = models.BooleanField(default=False)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-featured","-created_at","id"]
        constraints = [
            models.CheckConstraint(condition=Q(price__gt=0), name="positive_product_price"),
            models.CheckConstraint(condition=Q(old_price__isnull=True)|Q(old_price__gt=models.F("price")), name="old_price_above_current")]
    def __str__(self): return self.name_en
    def clean(self):
        if self.old_price is not None and self.old_price <= self.price:
            raise ValidationError({"old_price":"Original price must exceed current price."})

class ProductImage(models.Model):
    product=models.ForeignKey(Product,on_delete=models.CASCADE,related_name="gallery")
    image=models.ImageField(upload_to="products/gallery/%Y/%m/",validators=[validate_photo])
    position=models.PositiveIntegerField(default=0)
    class Meta: ordering=["position","id"]
    def __str__(self): return f"{self.product.name_en} · {self.position}"

class StoreSettings(models.Model):
    hero_image = models.ImageField(upload_to="store/",blank=True,validators=[validate_photo])
    delivery_fee = models.PositiveIntegerField(default=0, help_text="AMD; verify real rate before launch")
    delivery_area_hy = models.CharField(max_length=200, default="Ճշտվում է պատվերի հաստատման ժամանակ")
    delivery_area_ru = models.CharField(max_length=200, default="Уточняется при подтверждении")
    delivery_area_en = models.CharField(max_length=200, default="Confirmed when we accept the order")
    pickup_address = models.CharField(max_length=240, blank=True)
    phone = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    online_payment_enabled = models.BooleanField(default=False, help_text="Enable only once a real hosted card-payment provider is arranged.")
    class Meta:
        verbose_name = "Store settings"
        verbose_name_plural = "Store settings"
    def __str__(self): return "Grigoryans Flowers"
    @classmethod
    def current(cls):
        return cls.objects.get_or_create(pk=1)[0]

class Order(models.Model):
    class Status(models.TextChoices):
        NEW="new","New"
        CONFIRMED="confirmed","Confirmed"
        PREPARING="preparing","Preparing"
        READY="ready","Ready"
        DELIVERED="delivered","Completed"
        CANCELLED="cancelled","Cancelled"
    class Payment(models.TextChoices):
        CASH="cash","Cash on receipt"
        CARD="card","Online card (hosted payment link)"
    class PaymentState(models.TextChoices):
        UNPAID="unpaid","Unpaid"
        PAID="paid","Paid (verified by staff)"
        REFUNDED="refunded","Refunded (verified by staff)"
    class Fulfillment(models.TextChoices):
        DELIVERY="delivery","Delivery"
        PICKUP="pickup","Pickup"
    token=models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    request_id=models.UUIDField(unique=True, editable=False)
    session_key=models.CharField(max_length=64, blank=True, editable=False)
    customer=models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    name=models.CharField(max_length=160)
    phone=models.CharField(max_length=50)
    email=models.EmailField(blank=True)
    recipient=models.CharField(max_length=160, blank=True)
    fulfillment=models.CharField(max_length=12, choices=Fulfillment.choices)
    address=models.CharField(max_length=350, blank=True)
    note=models.TextField(blank=True, max_length=800)
    payment=models.CharField(max_length=12, choices=Payment.choices)
    payment_state=models.CharField(max_length=12, choices=PaymentState.choices, default=PaymentState.UNPAID)
    payment_url=models.URLField(blank=True, max_length=700)
    status=models.CharField(max_length=20, choices=Status.choices, default=Status.NEW)
    subtotal=models.PositiveIntegerField()
    delivery_fee=models.PositiveIntegerField(default=0)
    total=models.PositiveIntegerField()
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta: ordering=["-created_at"]
    @property
    def reference(self): return "GF-"+str(self.pk).zfill(6)
    def __str__(self): return self.reference
    def clean(self):
        if self.payment_url:
            parsed=urlparse(self.payment_url)
            if self.payment != self.Payment.CARD or parsed.scheme != "https" or parsed.hostname not in settings.PAYMENT_LINK_HOSTS or parsed.username or parsed.password:
                raise ValidationError({"payment_url":"Use an HTTPS link from an approved payment provider."})
        if self.pk:
            previous=Order.objects.filter(pk=self.pk).values_list("status",flat=True).first()
            if previous == self.Status.CANCELLED and self.status != previous:
                raise ValidationError({"status":"Cancelled orders cannot be reopened."})
            if self.status==self.Status.CANCELLED and previous != self.Status.CANCELLED:
                raise ValidationError({"status":"Use the Cancel & restore stock admin action."})

class OrderItem(models.Model):
    order=models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product=models.ForeignKey(Product, on_delete=models.PROTECT)
    name=models.CharField(max_length=160)
    name_hy=models.CharField(max_length=160,blank=True)
    name_ru=models.CharField(max_length=160,blank=True)
    quantity=models.PositiveIntegerField()
    unit_price=models.PositiveIntegerField()
    @property
    def line_total(self): return self.quantity*self.unit_price
    def __str__(self): return f"{self.quantity} × {self.name}"
