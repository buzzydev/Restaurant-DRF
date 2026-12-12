from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .views import MeView, RegisterView, VerifyOTPView
from . import views

urlpatterns = [
    path("register/", RegisterView.as_view()),
    path("verify/", VerifyOTPView.as_view()),
    path("login/", TokenObtainPairView.as_view()),
    path("refresh/", TokenRefreshView.as_view()),
    path("me/", MeView.as_view()),
    path("category/", views.Category_ListAPIView.as_view()),
    path("dishes/", views.Dishes_ListAPIView.as_view()),
    path("dishes/<int:pk>/", views.Dish_RetrieveAPIView.as_view()),
    path("orders/", views.OrderListCreateView.as_view()),
    path("orders/<int:pk>/", views.OrderDetailView.as_view()),
    path("orders/<int:pk>/cancel/", views.OrderCancelView.as_view()),
    path("orders/<int:pk>/pay/", views.OrderPayView.as_view()),
    path("cards/", views.CardListCreateView.as_view()),
    path("cards/<int:pk>/topup/", views.CardTopupView.as_view()),
    path("admin/dishes/", views.AdminDishListCreateView.as_view()),
    path("admin/dishes/<int:pk>/", views.AdminDishDetailView.as_view()),
    path("admin/orders/", views.AdminOrderListView.as_view()),
    path("admin/orders/<int:pk>/status/", views.AdminOrderStatusUpdateView.as_view()),
    path("admin/categorys/", views.AdminCategoryListCreateView.as_view()),
    path("admin/images/", views.AdminImageListCreateView.as_view()),


]