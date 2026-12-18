from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, serializers
from rest_framework.pagination import LimitOffsetPagination
from rest_framework.permissions import IsAdminUser
from rest_framework.parsers import MultiPartParser, FormParser

from drf_spectacular.utils import (
    extend_schema,
    OpenApiParameter,
    inline_serializer,
)

from django.db.models import Q

from products.models import Product, ProductStatus

from .serializers import (
    ProductListSerializer,
    ProductDetailSerializer,
    ProductCreateSerializer,
)

from core.serializers import Message, MessageSerializer


# ==================================================
# Response Helpers
# ==================================================

def mutation_response(name, result_serializer):
    return inline_serializer(
        name=name,
        fields={
            "message": MessageSerializer(),
            "results": result_serializer,
        },
    )


def mutation_error_response(name):
    return inline_serializer(
        name=name,
        fields={
            "message": MessageSerializer(),
            "results": serializers.DictField(),
        },
    )


def success_response(
    message,
    results,
    http_status=status.HTTP_200_OK,
):
    return Response(
        {
            "message": Message("success", message).show_message(),
            "results": results,
        },
        status=http_status,
    )


def error_response(
    message,
    results=None,
    http_status=status.HTTP_400_BAD_REQUEST,
):
    return Response(
        {
            "message": Message("error", message).show_message(),
            "results": results if results is not None else {},
        },
        status=http_status,
    )


def not_found_response(message):
    return Response(
        Message("error", message).show_message(),
        status=status.HTTP_404_NOT_FOUND,
    )


# ==================================================
# Product API
# ==================================================


class ProductListApiView(APIView):

    @extend_schema(
        summary="Retrieve Product List",
        description=(
            "Retrieve a paginated list of products available in the system. "
            "This endpoint supports searching products by their title and description "
            "using the search query parameter. "
            "Pagination is handled using limit and offset query parameters. "
            "The response includes the total number of products, "
            "next and previous page URLs, and product results."
        ),
        tags=["Product"],
        parameters=[
            OpenApiParameter(
                name="search",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Search products by title or description.",
                required=False,
            ),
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
                Message(
                    "error",
                    "عبارت جستجو نمی‌تواند خالی باشد",
                ).show_message(),
                status=status.HTTP_400_BAD_REQUEST,
            )

        if search:
            products = products.filter(
                Q(title__icontains=search)
                | Q(description__icontains=search)
            )

        paginator = LimitOffsetPagination()

        result = paginator.paginate_queryset(
            products,
            request,
            view=self,
        )

        serializer = ProductListSerializer(
            result,
            many=True,
            context={"request": request},
        )

        return paginator.get_paginated_response(serializer.data)


# ==================================================
# Product Create
# ==================================================


class ProductCreateApiView(APIView):
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [IsAdminUser]

    @extend_schema(
        summary="Create New Product",
        description=(
            "Create a new product in the system. "
            "This endpoint is restricted to authenticated administrators. "
            "The request supports multipart/form-data, allowing administrators "
            "to upload product images along with product information. "
            "The product data is validated using ProductCreateSerializer. "
            "If validation succeeds, the product is saved and its complete "
            "serialized information is returned alongside a success message. "
            "If validation fails, detailed serializer errors are returned."
        ),
        tags=["Product"],
        request=ProductCreateSerializer,
        responses={
            201: mutation_response(
                "CreateProductResponse",
                ProductCreateSerializer(),
            ),
            400: mutation_error_response("CreateProductError"),
        },
    )
    def post(self, request):

        serializer = ProductCreateSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save()

            return success_response(
                "محصول با موفقیت ایجاد شد",
                serializer.data,
                status.HTTP_201_CREATED,
            )

        return error_response(
            "اطلاعات وارد شده نامعتبر است",
            serializer.errors,
            status.HTTP_400_BAD_REQUEST,
        )


# ==================================================
# Product Detail
# ==================================================


class ProductDetailApiView(APIView):
    permission_classes = [IsAdminUser]

    @extend_schema(
        summary="Retrieve Product Details",
        description=(
            "Retrieve detailed information about an active product "
            "using its unique slug. "
            "This endpoint is restricted to authenticated administrators. "
            "The response contains the complete product information "
            "serialized using ProductDetailSerializer. "
            "If no active product exists with the provided slug, "
            "a 404 response is returned."
        ),
        tags=["Product"],
        parameters=[
            OpenApiParameter(
                name="slug",
                type=str,
                location=OpenApiParameter.PATH,
                required=True,
                description="Unique slug of the product.",
            ),
        ],
        responses={
            200: ProductDetailSerializer,
            404: MessageSerializer,
        },
    )
    def get(self, request, slug):

        try:
            product = Product.objects.get(
                slug=slug,
                status=ProductStatus.ACTIVE,
            )

            ser = ProductDetailSerializer(
                instance=product,
                context={"request": request},
            )

            return Response(
                ser.data,
                status=status.HTTP_200_OK,
            )

        except Product.DoesNotExist:
            return not_found_response("محصول یافت نشد")


# ==================================================
# Product Update
# ==================================================


class ProductUpdateApiView(APIView):
    permission_classes = [IsAdminUser]
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(
        summary="Update Product",
        description=(
            "Update an existing product using its unique slug. "
            "This endpoint is restricted to authenticated administrators. "
            "Administrators can partially update product information, "
            "including its title, description, price, stock, category, "
            "status, and image. "
            "The request supports multipart/form-data for image uploads. "
            "The provided data is validated using ProductDetailSerializer. "
            "If validation succeeds, the updated product information "
            "is returned alongside a success message. "
            "If validation fails, detailed serializer errors are returned. "
            "A 404 response is returned if the requested product does not exist."
        ),
        tags=["Product"],
        parameters=[
            OpenApiParameter(
                name="slug",
                type=str,
                location=OpenApiParameter.PATH,
                required=True,
                description="Unique slug of the product to update.",
            ),
        ],
        request=ProductDetailSerializer,
        responses={
            200: mutation_response(
                "UpdateProductResponse",
                ProductDetailSerializer(),
            ),
            400: mutation_error_response("UpdateProductError"),
            404: MessageSerializer,
        },
    )
    def put(self, request, slug):

        try:
            product = Product.objects.get(slug=slug)

            ser = ProductDetailSerializer(
                instance=product,
                data=request.data,
                partial=True,
            )

            if ser.is_valid():
                ser.save()

                return success_response(
                    f"محصول {ser.data.get('title')} با موفقیت بروزرسانی شد",
                    ser.data,
                    status.HTTP_200_OK,
                )

            return error_response(
                "اطلاعات وارد شده نامعتبر است",
                ser.errors,
                status.HTTP_400_BAD_REQUEST,
            )

        except Product.DoesNotExist:
            return not_found_response("محصول یافت نشد")


# ==================================================
# Product Delete
# ==================================================


class ProductDeleteApiView(APIView):
    permission_classes = [IsAdminUser]

    @extend_schema(
        summary="Delete Product",
        description=(
            "Permanently delete an existing product using its unique slug. "
            "This endpoint is restricted to authenticated administrators. "
            "If the product exists, it will be permanently removed from "
            "the database and a success message will be returned. "
            "If no product exists with the provided slug, "
            "a 404 response will be returned."
        ),
        tags=["Product"],
        parameters=[
            OpenApiParameter(
                name="slug",
                type=str,
                location=OpenApiParameter.PATH,
                required=True,
                description="Unique slug of the product to delete.",
            ),
        ],
        responses={
            200: MessageSerializer,
            404: MessageSerializer,
        },
    )
    def delete(self, request, slug):

        try:
            product = Product.objects.get(slug=slug)

            product.delete()

            return Response(
                Message(
                    "success",
                    "محصول با موفقیت حذف شد",
                ).show_message(),
                status=status.HTTP_200_OK,
            )

        except Product.DoesNotExist:
            return not_found_response("محصول یافت نشد")