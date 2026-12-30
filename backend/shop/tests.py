import json, uuid
from django.test import TestCase, Client, override_settings
from django.core.management import call_command
from django.contrib.auth.models import User
from .models import Product, Order, StoreSettings
from .services import cancel_order

class StoreTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo",verbosity=0)
    def body(self,**kwargs):
        p=Product.objects.first()
        return {**dict(request_id=str(uuid.uuid4()),name="Test buyer",phone="+37400000000",email="buyer@example.invalid",
            recipient="",fulfillment="delivery",address="Example address",note="",payment="cash",
            items=[{"id":p.pk,"quantity":2}]),**kwargs}
    def create(self,body): return self.client.post("/api/checkout/",body,content_type="application/json")
    def test_catalog(self):
        response=self.client.get("/api/catalog/")
        self.assertEqual(response.status_code,200)
        self.assertEqual(len(response.json()["products"]),6)
        self.assertIn("hy",response.json()["products"][0]["name"])
    def test_guest_order_price_stock_and_idempotency(self):
        p=Product.objects.first()
        store=StoreSettings.current()
        store.delivery_fee=1500;store.save()
        body=self.body(items=[{"id":p.id,"quantity":2,"price":1}])
        result=self.create(body)
        self.assertEqual(result.status_code,201,result.content)
        self.assertEqual(result.json()["total"],2*p.price+1500)
        self.assertEqual(self.create(body).json()["token"],result.json()["token"])
        p.refresh_from_db()
        self.assertEqual(p.stock,8)
        self.assertEqual(Order.objects.count(),1)
        tracked=self.client.get("/api/orders/"+result.json()["token"]+"/").json()
        self.assertNotIn("phone",tracked)
        self.assertNotIn("address",tracked)
    def test_bad_quantity_and_stock(self):
        p=Product.objects.first()
        self.assertEqual(self.create(self.body(items=[{"id":p.id,"quantity":21}])).status_code,400)
        self.assertEqual(self.create(self.body(items=[{"id":p.id,"quantity":11}])).status_code,409)
        p.refresh_from_db();self.assertEqual(p.stock,10)
    def test_pickup_no_address(self):
        result=self.create(self.body(fulfillment="pickup",address=""))
        self.assertEqual(result.status_code,201)
        self.assertEqual(result.json()["delivery_fee"],0)
    def test_delivery_address_required(self):
        self.assertEqual(self.create(self.body(address="")).status_code,400)
    def test_card_disabled_and_pending(self):
        self.assertEqual(self.create(self.body(payment="card")).status_code,409)
        config=StoreSettings.current();config.online_payment_enabled=True;config.save()
        result=self.create(self.body(payment="card"))
        self.assertEqual(result.status_code,201)
        self.assertEqual(result.json()["payment_state"],"unpaid")
    def test_cancel_stock_once(self):
        result=self.create(self.body())
        order=Order.objects.get(token=result.json()["token"])
        self.assertTrue(cancel_order(order.pk))
        self.assertFalse(cancel_order(order.pk))
        self.assertEqual(Product.objects.first().stock,10)
    def test_account_and_orders(self):
        result=self.client.post("/api/signup/",{"username":"demo_buyer","email":"buyer@example.invalid",
            "password1":"S9!a-Upscale-Flower","password2":"S9!a-Upscale-Flower"},content_type="application/json")
        self.assertEqual(result.status_code,201,result.content)
        self.assertEqual(self.create(self.body()).status_code,201)
        self.assertEqual(len(self.client.get("/api/orders/").json()["orders"]),1)
        self.client.post("/api/logout/",{},content_type="application/json")
        self.assertEqual(self.client.get("/api/orders/").status_code,401)
    def test_csrf(self):
        client=Client(enforce_csrf_checks=True)
        self.assertEqual(client.post("/api/checkout/",self.body(),content_type="application/json").status_code,403)
    def test_admin_dashboard(self):
        u=User.objects.create_superuser("admin","admin@example.invalid","T3st-Long-Password")
        self.client.force_login(u)
        self.assertContains(self.client.get("/admin/"),"Store overview")
