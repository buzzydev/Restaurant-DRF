from django.contrib import admin
from .models import User, Dish, Category, Card, Order, OrderItem, Image

# Register your models here.

admin.site.register(User),
admin.site.register(Dish),
admin.site.register(Card),
admin.site.register(Category),
admin.site.register(Order),
admin.site.register(OrderItem),
admin.site.register(Image)


