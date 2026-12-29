from django.urls import path
from . import views
urlpatterns=[
    path("catalog/",views.catalog),path("session/",views.session),path("signup/",views.signup),
    path("login/",views.signin),path("logout/",views.signout),path("checkout/",views.checkout),
    path("orders/",views.my_orders),path("orders/<uuid:token>/",views.order_detail),
]
