from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, serializers
from drf_spectacular.utils import extend_schema, OpenApiParameter, inline_serializer
from products.models import Product, ProductStatus
from .serializers import (
    ProductListSerializer,
    ProductDetailSerializer,
    ProductCreateSerializer,
)
from core.serializers import Message, MessageSerializer
from rest_framework.pagination import LimitOffsetPagination
from django.db.models import Q
from rest_framework.permissions import IsAdminUser
from rest_framework.parsers import MultiPartParser, FormParser


class ProductListApiView(APIView):
    @extend_schema(
        summary="Retrieve Product List",
        tags=["Product"],
        parameters=[
            OpenApiParameter(
                name="search",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Search articles by title or content.",
                required=False,
            )
        ],
        responses={
            200: inline_serializer(
                name="PaginatedProductList",
                fields={
                    "count": serializers.IntegerField(),
                    "next": serializers.URLField(allow_null=True),
                    "previous": serializers.URLField(allow_null=True),
                    "results": ProductListSerializer(many=True),
                },
            ),
            400: MessageSerializer,
        },
    )
    def get(self, request):
        products = Product.objects.all()
        search = request.query_params.get("search")
        if search is not None and not search.strip():
            return Response(
                Message("error", "عبارت جستجو نمی‌تواند خالی باشد").show_message(),
                status=status.HTTP_400_BAD_REQUEST,
            )
        if search:
            products = products.filter(
                Q(title__icontains=search) | Q(description__icontains=search)
            )
        paginator = LimitOffsetPagination()

        result = paginator.paginate_queryset(products, request, view=self)

        serializer = ProductListSerializer(
            result, many=True, context={"request": request}
        )

        return paginator.get_paginated_response(serializer.data)


class ProductCreateApiView(APIView):
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [
        IsAdminUser,
    ]

    @extend_schema(
        summary="Create New Product",
        tags=["Product"],
        request=ProductCreateSerializer,
        responses={
            201: inline_serializer(
                name="CreateProduct",
                fields={
                    "message": MessageSerializer(),
                    "results": ProductListSerializer(),
                },
            ),
            400: MessageSerializer,
        },
    )
    def post(self, request):
        serializer = ProductCreateSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(
                {
                    "message": Message(
                        "success", "محصول با موفقیت ثبت شد"
                    ).show_message(),
                    "results": serializer.data,
                },
                status=status.HTTP_201_CREATED,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ProductDetailApiView(APIView):
    permission_classes = [
        IsAdminUser,
    ]

    @extend_schema(
        summary="Product Detail ApiView",
        tags=[
            "Product",
        ],
        responses={
            201: inline_serializer(
                name="CreateProduct",
                fields={
                    "message": MessageSerializer(),
                    "results": ProductDetailSerializer(),
                },
            ),
            400: MessageSerializer,
            404: MessageSerializer,
        },
    )
    def get(self, request, slug):
        try:
            product = Product.objects.get(slug=slug, status=ProductStatus.ACTIVE)
            ser = ProductDetailSerializer(
                instance=product, context={"request": request}
            )
            return Response(ser.data, status=status.HTTP_200_OK)
        except Product.DoesNotExist:
            return Response(
                Message("error", "محصول یافت نشد").show_message(),
                status=status.HTTP_404_NOT_FOUND,
            )


class ProductUpdateApiView(APIView):
    @extend_schema(
        summary="Product Update ApiView",
        tags=[
            "Product",
        ],
        request=ProductDetailSerializer,
        responses={
            200: MessageSerializer,
            400: MessageSerializer,
            404: MessageSerializer,
        },
    )
    def put(self, request, slug):
        try:
            product = Product.objects.get(slug=slug)
            ser = ProductDetailSerializer(
                instance=product, data=request.data, partial=True
            )
            if ser.is_valid():
                ser.save()
                return Response(
                    {
                        "message": Message(
                            "success", f"محصول {product.title} با موفقیت بروزرسانی شد"
                        ).show_message(),
                        "results": ser.data,
                    },
                    status=status.HTTP_200_OK,
                )
            return Response(
                Message("error", "تمامی قسمت ها باید به درستی پر شوند").show_message(),
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Product.DoesNotExist:
            return Response(
                Message("error", "محصول یافت نشد").show_message(),
                status=status.HTTP_404_NOT_FOUND,
            )


class ProductDeleteApiView(APIView):
    permission_classes = [
        IsAdminUser,
    ]

    @extend_schema(
        summary="Product Delete ApiView",
        tags=[
            "Product",
        ],
        responses={200: MessageSerializer, 404: MessageSerializer},
    )
    def delete(self, request, slug):
        try:
            product = Product.objects.get(slug=slug)
            product.delete()
            return Response(
                Message("success", "محصول با موفقیت حذف شد").show_message(),
                status=status.HTTP_200_OK,
            )
        except Product.DoesNotExist:
            return Response(
                Message("error", "محصول یافت نشد").show_message(),
                status=status.HTTP_404_NOT_FOUND,
            )
