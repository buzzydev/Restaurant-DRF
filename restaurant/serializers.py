from rest_framework import serializers
from . import models
from .models import User, Order, OrderItem, Dish


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = [
            "username",
            "email",
            "full_name",
            "password",
            "confirm_password",
        ]

    def validate_username(self, value):
        check = User.objects.filter(username=value).first()
        uzunligi = len(value)
        if check:
            raise serializers.ValidationError(
                detail="Username allaqachon band!"
            )
        elif uzunligi < 5:
            raise serializers.ValidationError(
                detail="Username 5 ta harfdan kam bo`lmasligi lozim"
            )
        return value

    def validate_email(self, value):
        check = User.objects.filter(email=value).first()
        if check:
            raise serializers.ValidationError(
                detail="Email allaqachon ishlatilgan"
            )
        return value

    def validate(self, data):
        if data.get("password") != data.get("confirm_password"):
            raise serializers.ValidationError(
                {"confirm_password": "Parollar mos emas"}
            )
        return data

    def create(self, validated_data):
        validated_data.pop("confirm_password")
        return User.objects.create_user(**validated_data)


class VerifyOTPSerializer(serializers.Serializer):
    email = serializers.EmailField()
    code = serializers.CharField(min_length=6, max_length=6)

    def validate_email(self, value):
        return value.strip().lower()


class MeSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "username", "email", "full_name", "is_staff")
        read_only_fields = ("id", "is_staff")


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = models.Category
        fields = ["id", "name"]


class DishSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.Dish
        fields = "__all__"


class OrderItemSerializer(serializers.ModelSerializer):
    dish_name = serializers.CharField(read_only=True)

    class Meta:
        model = OrderItem
        fields = ["id", "dish", "dish_name", "quantity", "price"]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            "id",
            "user",
            "total_price",
            "status",
            "is_paid",
            "created_at",
            "items",
        ]


class CardSerializer(serializers.ModelSerializer):
    masked_number = serializers.SerializerMethodField()

    class Meta:
        model = models.Card
        fields = ["id", "number", "masked_number", "balance"]

    def get_masked_number(self, obj):
        return f"**** **** **** {obj.number[-4:]}"


class AdminDishSerializer(serializers.ModelSerializer):
    class Meta:
        model = Dish
        fields = "__all__"


class AdminCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = models.Category
        fields = ["id", "name"]


class AdminImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.Image
        fields = "__all__"


class AdminOrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = "__all__"


class AdminOrderStatusUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = ["status"]


class ImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.Image
        fields = ["image"]
