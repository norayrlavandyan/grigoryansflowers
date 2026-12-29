from django.core.management.base import BaseCommand
from shop.models import Category,Product,StoreSettings

CATEGORIES=[
("bouquets","Ծաղկեփնջեր","Букеты","Bouquets"),
("roses","Վարդեր","Розы","Roses"),
("tulips","Կակաչներ","Тюльпаны","Tulips"),
("boxes","Ծաղիկներ տուփով","Цветы в коробке","Flower boxes"),
]
PRODUCTS=[
("petal-dream","bouquets","Նուրբ երազանք","Нежная мечта","Petal Dream",15500,18000,0),
("red-romance","roses","Կարմիր սեր","Красная любовь","Red Romance",19900,None,1),
("ivory","roses","Փղոսկրի նրբություն","Слоновая кость","Ivory Grace",14500,None,2),
("spring","tulips","Գարնանային ժպիտ","Весенняя улыбка","Spring Smile",11900,14000,3),
("rose-box","boxes","Վարդագույն հեքիաթ","Розовая сказка","Rose Reverie",23500,None,4),
("sunshine","bouquets","Արևի շող","Луч солнца","Sunshine",12500,None,5),
]
class Command(BaseCommand):
    help="Create example catalog only; replace all demo stock, photographs, prices and delivery settings before selling."
    def handle(self,*args,**kwargs):
        for i,(slug,hy,ru,en) in enumerate(CATEGORIES):
            Category.objects.get_or_create(slug=slug,defaults=dict(name_hy=hy,name_ru=ru,name_en=en,position=i))
        for slug,category,hy,ru,en,price,old,img in PRODUCTS:
            Product.objects.get_or_create(slug=slug,defaults=dict(category=Category.objects.get(slug=category),
                name_hy=hy,name_ru=ru,name_en=en,price=price,old_price=old,stock=10,featured=True,demo_image=img,
                description_hy="Նուրբ ձևավորմամբ ծաղկային կոմպոզիցիա։ Նմուշային ապրանք է։",
                description_ru="Цветочная композиция в нежном оформлении. Демонстрационный товар.",
                description_en="An elegantly arranged floral composition. Demonstration product."))
        StoreSettings.current()
        self.stdout.write(self.style.SUCCESS("Demo catalog ready. Replace example data before publishing."))
