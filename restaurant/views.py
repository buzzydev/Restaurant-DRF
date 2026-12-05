from django.shortcuts import get_object_or_404
from django.core.mail import send_mail
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
import random
from datetime import timedelta
from django.utils import timezone

from .models import EmailOTP
from .serializers import MeSerializer, RegisterSerializer, VerifyOTPSerializer, CardSerializer, OrderSerializer
from . import models, serializers
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from .permissions import IsOwner

from rest_framework.exceptions import ValidationError

from .models import Card, Dish, Order, OrderItem
from .permissions import IsRestaurantAdmin

from rest_framework.generics import (
    ListAPIView,
    RetrieveAPIView,
)

from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.filters import OrderingFilter, SearchFilter

def send_otp_email(user, code):
    send_mail(
        subject="Email tasdiqlash kodi (OTP)",
        message=f"Tasdiqlash kodingiz: {code}\nKod 5 daqiqa amal qiladi.",
        from_email=None,
        recipient_list=[user.email],
        fail_silently=False,
    )

class RegisterView(generics.GenericAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = RegisterSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True) 

        with transaction.atomic():
            user = serializer.save(is_active=False)

            code = random.randint(100000, 999999)
            models.OTP_codes.objects.filter(user_id=user, is_used=False).update(is_used=True)
            otp_code = f"Sizning tasdiqlash kodingiz: {code}"
            models.OTP_codes.objects.create(
                user_id=user,
                email=user.email,
                code=code,
                expiration_time=timezone.now() + timedelta(minutes=5),
            )

        send_otp_email(user, otp_code)

        return Response(
            {
                "detail": "Ro'yxatdan o'tish yakunlandi. OTP kodi yuborildi.",
                "email": user.email,
            },
            status=status.HTTP_201_CREATED,
        )

class VerifyOTPView(APIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = VerifyOTPSerializer

    def post(self, request):
        serializer = VerifyOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"].strip().lower()
        code = serializer.validated_data["code"]

        with transaction.atomic():
            user = models.User.objects.select_for_update().filter(
                email__iexact=email,
                is_active=False,
                ).first()

            if user is None:
                return Response(
                    {"detail": "Faollashtirilmagan foydalanuvchi topilmadi."},
                    status=status.HTTP_404_NOT_FOUND,
                )

            otp = models.OTP_codes.objects.select_for_update().filter(
                user_id=user,
                email__iexact=email,
                code=code,
                is_used=False,
            ).order_by("-created_at").first()

            if (
                otp is None
                or otp.expiration_time is None
                or timezone.now() >= otp.expiration_time
            ):
                return Response(
                    {"detail": "OTP noto'g'ri yoki muddati tugagan."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            otp.is_used = True
            otp.save(update_fields=["is_used"])

            user.is_active = True
            user.save(update_fields=["is_active"])

            models.OTP_codes.objects.filter(user_id=user, is_used=False).update(is_used=True)

        return Response(
            {"detail": "Email tasdiqlandi. Akkaunt faollashtirildi."},
            status=status.HTTP_200_OK,
        )



# class RegisterView(APIView):
#     permission_classes = [permissions.AllowAny]

#     def post(self, request):
#         serializer = RegisterSerializer(data=request.data)

#         email = serializer.validated_data["email"]
#         username = serializer.validated_data["username"]
#         password = serializer.validated_data["password"]

#         user = models.User.objects.filter(email__iexact=email, is_active=False).first()
#         if user:
#             user.username = username
#             user.set_password(password)
#             user.is_active = False
#             user.save()
#         else:
#             user = models.User.objects.create_user(
#                 username=username,
#                 email=email,
#                 password=password,
#                 is_active=False,
#             )

#         EmailOTP.objects.filter(user=user, is_used=False).update(is_used=True)

#         otp = EmailOTP.objects.create(user=user)
#         send_otp_email(user, otp.code)

#         return Response(
#             {
#                 "detail": "Foydalanuvchi nofaol holatda yaratildi. 6 xonali OTP konsolga yuborildi.",
#                 "email": user.email,
#             },
#             status=status.HTTP_201_CREATED,
#         )


# class VerifyOTPView(APIView):
#     permission_classes = [permissions.AllowAny]

#     def post(self, request):
#         serializer = VerifyOTPSerializer(data=request.data)
#         serializer.is_valid(raise_exception=True)

#         email = serializer.validated_data["email"]
#         code = serializer.validated_data["code"]

#         user = models.User.objects.filter(email=email).first()
#         if not user:
#             return Response(
#                 {"detail": "Bundey email bilan foydalanuvchi topilmadi."},
#                 status=status.HTTP_404_NOT_FOUND,
#             )

#         otp = (
#             EmailOTP.objects.filter(user=user, code=code, is_used=False).order_by("-created_at").first()
#         )
#         otp.is_used = True
#         otp.save(update_fields=["is_used"])

#         user.is_active = True
#         user.save(update_fields=["is_active"])

#         return Response(
#             {"detail": "Email muvaffaqiyatli tasdiqlandi. Akkaunt faollashtirildi."},
#             status=status.HTTP_200_OK,
#         )


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = MeSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user

class Category_ListAPIView(ListAPIView):
    queryset = models.Category.objects.all()
    serializer_class = serializers.CategorySerializer
    # permission_classes = [AllowAny]  # Hamma kira oladi 
    permission_classes = [IsAuthenticated]  # Faqat tizimga kirganlar
    # permission_classes = [IsAdminUser]  # Faqat adminlar uchun
    # permission_classes = [IsAuthenticatedOrReadOnly]  # Mehmonlarga faqat ko'rish, ro'yxatdan o'tganlarga to'liq huquq

    def get_queryset(self):
        products = super().get_queryset()
        return products

class Dishes_ListAPIView(ListAPIView):
    queryset = models.Dish.objects.all()
    serializer_class = serializers.DishSerializer
    # permission_classes = [AllowAny]  # Hamma kira oladi 
    # permission_classes = [IsAuthenticated]  # Faqat tizimga kirganlar
    # permission_classes = [IsAdminUser]  # Faqat adminlar uchun
    # permission_classes = [IsAuthenticatedOrReadOnly]  # Mehmonlarga faqat ko'rish, ro'yxatdan o'tganlarga to'liq huquq
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["title", "owner"]  # ?search=...
    ordering_fields = ["price"]         # ?ordering=...

    def get_queryset(self):
        dishes = super().get_queryset()
        category = self.request.query_params.get("category")
        if category:
            dishes = models.Dish.objects.filter(category=category)

        min_price = self.request.query_params.get("min_price")
        if min_price:
            dishes = models.Dish.objects.filter(price__gte=min_price)

        max_price = self.request.query_params.get("max_price")
        if max_price:
            dishes = models.Dish.objects.filter(price__lte=max_price)

        return dishes

class Dish_RetrieveAPIView(RetrieveAPIView):
    permission_classes = [IsAuthenticated]
    queryset = models.Dish.objects.all()
    serializer_class = serializers.DishSerializer
    lookup_field = "pk"


class OrderListCreateView(generics.ListCreateAPIView):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        orders = Order.objects.filter(user=self.request.user).order_by("-id")

        order_status = self.request.query_params.get("status")

        if order_status:
            orders = orders.filter(status=order_status)

        return orders

    def create(self, request, *args, **kwargs):
        items = request.data.get("items")

        order = Order.objects.create(
            user=request.user,
            total_price=0,
            status="yangi",
            is_paid=False,
        )

        total_price = 0

        for item in items:
            dish_id = item.get("dish")
            quantity = int(item.get("quantity", 0))

            if quantity < 1:
                raise ValidationError({
                    "quantity": "Soni 1 dan kam bo'lmasin."
                })

            dish = Dish.objects.get(id=dish_id)

            OrderItem.objects.create(
                order=order,
                dish=dish,
                quantity=quantity,
                price=dish.price,
            )

            total_price += dish.price * quantity

        order.total_price = total_price
        order.save(update_fields=["total_price"])

        serializer = OrderSerializer(
            order,
            context={"request": request}
        )

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED
        )

class OrderDetailView(generics.RetrieveAPIView):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated, IsOwner]

# class OrderCancelView(APIView):
#     permission_classes = [IsAuthenticated]

#     def post(self, request, pk):
#         order = get_object_or_404(Order, pk=pk, user=request.user)

#         if order.status != "yangi" or order.is_paid:
#             return Response(
#                 {"error": "Faqat yangi va to'lanmagan buyurtmani bekor qilish mumkin."},
#                 status=status.HTTP_400_BAD_REQUEST,
#             )

#         order.status = "bekor_qilindi"
#         order.save()
#         return Response({"message": "Buyurtma bekor qilindi."})

# class OrderPayView(APIView):
#     permission_classes = [IsAuthenticated]

#     def post(self, request, pk):
#         order = get_object_or_404(Order, pk=pk, user=request.user)
#         card_id = request.data.get("card_id")

#         if order.is_paid or order.status == "bekor_qilindi":
#             return Response(
#                 {"error": "Bu buyurtmani to'lab bo'lmaydi."},
#                 status=status.HTTP_400_BAD_REQUEST,
#             )

#         card = get_object_or_404(Card, id=card_id, user=request.user)

#         if card.balance < order.total_price:
#             return Response(
#                 {"error": "Mablag' yetarli emas"},
#                 status=status.HTTP_400_BAD_REQUEST,
#             )

#         card.balance -= order.total_price
#         card.save()

#         order.is_paid = True
#         order.status = "tayyorlanmoqda"
#         order.save()

#         return Response({"message": "To'lov bajarildi."})


from django.db import transaction

class OrderCancelView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        with transaction.atomic():
            order = get_object_or_404(
                Order.objects.select_for_update(),
                pk=pk,
                user=request.user
            )

            if order.status != "yangi" or order.is_paid:
                return Response(
                    {
                        "error": (
                            "Faqat yangi va to'lanmagan "
                            "buyurtmani bekor qilish mumkin."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            order.status = "bekor_qilindi"
            order.save(update_fields=["status"])

        return Response(
            {"message": "Buyurtma bekor qilindi."},
            status=status.HTTP_200_OK,
        )


class OrderPayView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        card_id = request.data.get("card_id")

        if not card_id:
            return Response(
                {"error": "card_id yuborilishi shart."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            order = get_object_or_404(
                Order.objects.select_for_update(),
                pk=pk,
                user=request.user
            )

            if order.is_paid or order.status == "bekor_qilindi":
                return Response(
                    {"error": "Bu buyurtmani to'lab bo'lmaydi."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            card = get_object_or_404(
                Card.objects.select_for_update(),
                id=card_id,
                user=request.user
            )

            if card.balance < order.total_price:
                return Response(
                    {"error": "Mablag' yetarli emas."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            card.balance -= order.total_price
            card.save(update_fields=["balance"])

            order.is_paid = True
            order.status = "tayyorlanmoqda"
            order.save(
                update_fields=["is_paid", "status"]
            )

        return Response(
            {"message": "To'lov bajarildi."},
            status=status.HTTP_200_OK,
        )


class CardListCreateView(generics.ListCreateAPIView):
    serializer_class = CardSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Card.objects.filter(user=self.request.user).order_by("-id")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

from drf_spectacular.utils import extend_schema
class CardTopupView(APIView):
    serializer_class = serializers.CardTopupSerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=serializers.CardSerializer,
        responses={200: serializers.CardSerializer},
    )
    def post(self, request, pk):
        card = get_object_or_404(Card, pk=pk, user=request.user)
        
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        amount = serializer.validated_data["amount"]

        card.balance += amount
        card.save()
        return Response({"balance": card.balance})


class AdminDishListCreateView(generics.ListCreateAPIView):
    queryset = Dish.objects.all().order_by("-id")
    serializer_class = serializers.AdminDishSerializer
    permission_classes = [IsRestaurantAdmin]


class AdminDishDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Dish.objects.all()
    serializer_class = serializers.AdminDishSerializer
    permission_classes = [IsRestaurantAdmin]

class AdminOrderListView(generics.ListAPIView):
    serializer_class = serializers.AdminOrderSerializer
    permission_classes = [IsRestaurantAdmin]

    def get_queryset(self):
        queryset = Order.objects.select_related("user").order_by("-created_at")

        order_status = self.request.query_params.get("status")
        if order_status:
            queryset = queryset.filter(status__iexact=order_status)
            
        email = self.request.query_params.get("email")
        if email:
            queryset = queryset.filter(user__email__icontains=email)

        return queryset


class AdminOrderStatusUpdateView(generics.UpdateAPIView):
    queryset = Order.objects.all()
    serializer_class = serializers.AdminOrderStatusUpdateSerializer
    permission_classes = [IsRestaurantAdmin]

    FINAL_STATUSES = {"cancelled", "delivered"}

    def put(self, request, *args, **kwargs):
        order = self.get_object()

        if current_status in self.FINAL_STATUSES:
            return Response(
                {
                    "detail": f"'{order.status}' holatidagi buyurtmani o'zgartirib bo'lmaydi."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = self.get_serializer(order, data=request.data)
        serializer.is_valid()
        serializer.save()

        return Response(serializers.AdminOrderSerializer(order).data, status=status.HTTP_200_OK)