from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, serializers
from rest_framework.pagination import LimitOffsetPagination
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import IsAuthenticated, IsAdminUser

from drf_spectacular.utils import (
    extend_schema,
    OpenApiParameter,
    inline_serializer,
)

from django.db.models import Q

from core.serializers import MessageSerializer, Message

from .serializers import (
    ArticleListSerializer,
    ArticleDetailSerializer,
    ArticleCreateSerializer,
    TagSerializer,
    CategorySerializer,
    CommentCreateSerializer,
    CommentListSerializer,
    CommentDetailSerializer,
)

from articles.models import (
    Article,
    ArticleStatus,
    Tag,
    Category,
    Comment,
)


# ==================================================
# Response Helpers
# ==================================================

def mutation_response(name, result_serializer):
    """
    Standard response schema for successful Create and Update operations.
    """

    return inline_serializer(
        name=name,
        fields={
            "message": MessageSerializer(),
            "results": result_serializer,
        },
    )


def mutation_error_response(name):
    """
    Standard response schema for validation errors.
    """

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
# Article API
# ==================================================


class ArticleListApiView(APIView):

    @extend_schema(
        summary="Retrieve Article List",
        description=(
            "Retrieve a paginated list of published articles. "
            "Supports searching articles by title and content "
            "using the search query parameter."
        ),
        tags=["Article"],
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
                name="PaginatedArticleList",
                fields={
                    "count": serializers.IntegerField(),
                    "next": serializers.URLField(allow_null=True),
                    "previous": serializers.URLField(allow_null=True),
                    "results": ArticleListSerializer(many=True),
                },
            ),
            400: MessageSerializer,
        },
    )
    def get(self, request):

        articles = Article.objects.filter(
            status=ArticleStatus.PUBLISHED
        )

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
            articles = articles.filter(
                Q(title__icontains=search)
                | Q(content__icontains=search)
            )

        paginator = LimitOffsetPagination()

        result = paginator.paginate_queryset(
            articles,
            request,
            view=self,
        )

        serializer = ArticleListSerializer(
            result,
            many=True,
            context={"request": request},
        )

        return paginator.get_paginated_response(serializer.data)


class ArticleDetailApiView(APIView):

    @extend_schema(
        summary="Retrieve Article Details",
        description=(
            "Retrieve complete details of a published article using "
            "its unique slug. Returns article information, category, "
            "tags, author, and approved comments."
        ),
        tags=["Article"],
        parameters=[
            OpenApiParameter(
                name="slug",
                type=str,
                location=OpenApiParameter.PATH,
                required=True,
                description="Unique slug of the article.",
            )
        ],
        responses={
            200: ArticleDetailSerializer,
            404: MessageSerializer,
        },
    )
    def get(self, request, slug):

        try:
            article = Article.objects.get(
                slug=slug,
                status=ArticleStatus.PUBLISHED,
            )

            serializer = ArticleDetailSerializer(
                article,
                context={"request": request},
            )

            return Response(
                serializer.data,
                status=status.HTTP_200_OK,
            )

        except Article.DoesNotExist:
            return not_found_response("مقاله ای وجود ندارد")


class ArticleUpdateApiView(APIView):
    permission_classes = [IsAdminUser]

    @extend_schema(
        summary="Update Article",
        description=(
            "Update an existing article using its unique slug. "
            "Administrators can partially modify article information, "
            "including its title, content, category, tags, and image."
        ),
        tags=["Article"],
        request=ArticleCreateSerializer,
        responses={
            200: mutation_response(
                "UpdateArticleResponse",
                ArticleCreateSerializer(),
            ),
            400: mutation_error_response("UpdateArticleError"),
            404: MessageSerializer,
        },
    )
    def put(self, request, slug):

        try:
            article = Article.objects.get(slug=slug)

            ser = ArticleCreateSerializer(
                instance=article,
                data=request.data,
                partial=True,
            )

            if ser.is_valid():
                ser.save()

                return success_response(
                    "مقاله با موفقیت ویرایش شد",
                    ser.data,
                    status.HTTP_200_OK,
                )

            return error_response(
                "اطلاعات وارد شده نامعتبر است",
                ser.errors,
                status.HTTP_400_BAD_REQUEST,
            )

        except Article.DoesNotExist:
            return not_found_response("مقاله ای وجود ندارد")


class ArticleCreateApiView(APIView):
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [IsAdminUser]

    @extend_schema(
        summary="Create New Article",
        description=(
            "Create a new article. Only authenticated administrators "
            "can access this endpoint. Supports multipart/form-data "
            "for uploading article images."
        ),
        tags=["Article"],
        request=ArticleCreateSerializer,
        responses={
            201: mutation_response(
                "CreateArticleResponse",
                ArticleCreateSerializer(),
            ),
            400: mutation_error_response("CreateArticleError"),
        },
    )
    def post(self, request):

        ser = ArticleCreateSerializer(data=request.data)

        if ser.is_valid():
            ser.save(author=request.user)

            return success_response(
                "مقاله با موفقیت ایجاد شد",
                ser.data,
                status.HTTP_201_CREATED,
            )

        return error_response(
            "اطلاعات وارد شده نامعتبر است",
            ser.errors,
            status.HTTP_400_BAD_REQUEST,
        )


class ArticleDeleteApiView(APIView):
    permission_classes = [IsAdminUser]

    @extend_schema(
        summary="Delete Article",
        description=(
            "Permanently delete an existing article using its unique slug. "
            "Only authenticated administrators are allowed to perform this operation."
        ),
        tags=["Article"],
        responses={
            204: None,
            404: MessageSerializer,
        },
    )
    def delete(self, request, slug):

        try:
            article = Article.objects.get(slug=slug)
            article.delete()

            return Response(
                status=status.HTTP_204_NO_CONTENT,
            )

        except Article.DoesNotExist:
            return not_found_response("مقاله یافت نشد")


# ==================================================
# Tag API
# ==================================================


class TagListApiView(APIView):

    @extend_schema(
        summary="Retrieve Tag List",
        description=(
            "Retrieve a list of all available tags "
            "used for categorizing articles."
        ),
        tags=["Tag"],
        responses={
            200: TagSerializer(many=True),
        },
    )
    def get(self, request):

        tags = Tag.objects.all()

        ser = TagSerializer(
            instance=tags,
            many=True,
        )

        return Response(
            ser.data,
            status=status.HTTP_200_OK,
        )


class TagCreateApiView(APIView):
    permission_classes = [IsAdminUser]

    @extend_schema(
        summary="Create New Tag",
        description=(
            "Create a new tag for categorizing and organizing articles. "
            "Only authenticated administrators can access this endpoint."
        ),
        tags=["Tag"],
        request=TagSerializer,
        responses={
            201: mutation_response(
                "CreateTagResponse",
                TagSerializer(),
            ),
            400: mutation_error_response("CreateTagError"),
        },
    )
    def post(self, request):

        ser = TagSerializer(data=request.data)

        if ser.is_valid():
            ser.save()

            return success_response(
                "تگ با موفقیت ایجاد شد",
                ser.data,
                status.HTTP_201_CREATED,
            )

        return error_response(
            "اطلاعات وارد شده نامعتبر است",
            ser.errors,
            status.HTTP_400_BAD_REQUEST,
        )


class TagDetailApiView(APIView):

    @extend_schema(
        summary="Retrieve Tag Details",
        description=(
            "Retrieve detailed information about a specific tag using its ID."
        ),
        tags=["Tag"],
        parameters=[
            OpenApiParameter(
                name="id",
                type=int,
                location=OpenApiParameter.PATH,
                required=True,
                description="Unique ID of the tag.",
            )
        ],
        responses={
            200: TagSerializer,
            404: MessageSerializer,
        },
    )
    def get(self, request, id):

        try:
            tag = Tag.objects.get(id=id)

            ser = TagSerializer(instance=tag)

            return Response(
                ser.data,
                status=status.HTTP_200_OK,
            )

        except Tag.DoesNotExist:
            return not_found_response("تگ یافت نشد")


class TagUpdateApiView(APIView):
    permission_classes = [IsAdminUser]

    @extend_schema(
        summary="Update Tag",
        description=(
            "Update an existing tag using its ID. "
            "Administrators can partially modify tag information."
        ),
        tags=["Tag"],
        parameters=[
            OpenApiParameter(
                name="id",
                type=int,
                location=OpenApiParameter.PATH,
                required=True,
                description="Unique ID of the tag.",
            )
        ],
        request=TagSerializer,
        responses={
            200: mutation_response(
                "UpdateTagResponse",
                TagSerializer(),
            ),
            400: mutation_error_response("UpdateTagError"),
            404: MessageSerializer,
        },
    )
    def put(self, request, id):

        try:
            tag = Tag.objects.get(id=id)

            ser = TagSerializer(
                instance=tag,
                data=request.data,
                partial=True,
            )

            if ser.is_valid():
                ser.save()

                return success_response(
                    "تگ با موفقیت ویرایش شد",
                    ser.data,
                    status.HTTP_200_OK,
                )

            return error_response(
                "اطلاعات وارد شده نامعتبر است",
                ser.errors,
                status.HTTP_400_BAD_REQUEST,
            )

        except Tag.DoesNotExist:
            return not_found_response("تگ یافت نشد")


class TagDeleteApiView(APIView):
    permission_classes = [IsAdminUser]

    @extend_schema(
        summary="Delete Tag",
        description=(
            "Permanently delete an existing tag using its ID. "
            "Only authenticated administrators can access this endpoint."
        ),
        tags=["Tag"],
        parameters=[
            OpenApiParameter(
                name="id",
                type=int,
                location=OpenApiParameter.PATH,
                required=True,
                description="Unique ID of the tag.",
            )
        ],
        responses={
            204: None,
            404: MessageSerializer,
        },
    )
    def delete(self, request, id):

        try:
            tag = Tag.objects.get(id=id)
            tag.delete()

            return Response(
                status=status.HTTP_204_NO_CONTENT,
            )

        except Tag.DoesNotExist:
            return not_found_response("تگ یافت نشد")


# ==================================================
# Category API
# ==================================================


class CategoryListApiView(APIView):

    @extend_schema(
        summary="Retrieve Category List",
        description=(
            "Retrieve a list of all available categories "
            "used for organizing articles."
        ),
        tags=["Category"],
        responses={
            200: CategorySerializer(many=True),
        },
    )
    def get(self, request):

        cats = Category.objects.all()

        ser = CategorySerializer(
            instance=cats,
            many=True,
        )

        return Response(
            ser.data,
            status=status.HTTP_200_OK,
        )


class CategoryDetailApiView(APIView):

    @extend_schema(
        summary="Retrieve Category Details",
        description=(
            "Retrieve detailed information about a specific category "
            "using its unique slug."
        ),
        tags=["Category"],
        parameters=[
            OpenApiParameter(
                name="slug",
                type=str,
                location=OpenApiParameter.PATH,
                required=True,
                description="Unique slug of the category.",
            )
        ],
        responses={
            200: CategorySerializer,
            404: MessageSerializer,
        },
    )
    def get(self, request, slug):

        try:
            cat = Category.objects.get(slug=slug)

            ser = CategorySerializer(instance=cat)

            return Response(
                ser.data,
                status=status.HTTP_200_OK,
            )

        except Category.DoesNotExist:
            return not_found_response("دسته بندی یافت نشد")


class CategoryCreateApiView(APIView):
    permission_classes = [IsAdminUser]

    @extend_schema(
        summary="Create New Category",
        description=(
            "Create a new category for organizing articles. "
            "Only authenticated administrators can access this endpoint."
        ),
        tags=["Category"],
        request=CategorySerializer,
        responses={
            201: mutation_response(
                "CreateCategoryResponse",
                CategorySerializer(),
            ),
            400: mutation_error_response("CreateCategoryError"),
        },
    )
    def post(self, request):

        ser = CategorySerializer(data=request.data)

        if ser.is_valid():
            ser.save()

            return success_response(
                "دسته بندی با موفقیت ایجاد شد",
                ser.data,
                status.HTTP_201_CREATED,
            )

        return error_response(
            "اطلاعات وارد شده نامعتبر است",
            ser.errors,
            status.HTTP_400_BAD_REQUEST,
        )


class CategoryUpdateApiView(APIView):
    permission_classes = [IsAdminUser]

    @extend_schema(
        summary="Update Category",
        description=(
            "Update an existing category using its unique slug. "
            "Administrators can partially modify category information."
        ),
        tags=["Category"],
        parameters=[
            OpenApiParameter(
                name="slug",
                type=str,
                location=OpenApiParameter.PATH,
                required=True,
                description="Unique slug of the category.",
            )
        ],
        request=CategorySerializer,
        responses={
            200: mutation_response(
                "UpdateCategoryResponse",
                CategorySerializer(),
            ),
            400: mutation_error_response("UpdateCategoryError"),
            404: MessageSerializer,
        },
    )
    def put(self, request, slug):

        try:
            cat = Category.objects.get(slug=slug)

            ser = CategorySerializer(
                instance=cat,
                data=request.data,
                partial=True,
            )

            if ser.is_valid():
                ser.save()

                return success_response(
                    "دسته بندی با موفقیت ویرایش شد",
                    ser.data,
                    status.HTTP_200_OK,
                )

            return error_response(
                "اطلاعات وارد شده نامعتبر است",
                ser.errors,
                status.HTTP_400_BAD_REQUEST,
            )

        except Category.DoesNotExist:
            return not_found_response("دسته بندی یافت نشد")


class CategoryDeleteApiView(APIView):
    permission_classes = [IsAdminUser]

    @extend_schema(
        summary="Delete Category",
        description=(
            "Permanently delete an existing category using its unique slug. "
            "Only authenticated administrators can access this endpoint."
        ),
        tags=["Category"],
        parameters=[
            OpenApiParameter(
                name="slug",
                type=str,
                location=OpenApiParameter.PATH,
                required=True,
                description="Unique slug of the category.",
            )
        ],
        responses={
            204: None,
            404: MessageSerializer,
        },
    )
    def delete(self, request, slug):

        try:
            cat = Category.objects.get(slug=slug)
            cat.delete()

            return Response(
                status=status.HTTP_204_NO_CONTENT,
            )

        except Category.DoesNotExist:
            return not_found_response("دسته بندی یافت نشد")


# ==================================================
# Comment API
# ==================================================


class CommentCreateApiView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Create New Comment",
        description=(
            "Submit a new comment for a published article. "
            "Users must be authenticated to submit comments. "
            "The comment will automatically be associated with the "
            "authenticated user and the specified article."
        ),
        tags=["Comment"],
        parameters=[
            OpenApiParameter(
                name="slug",
                type=str,
                location=OpenApiParameter.PATH,
                required=True,
                description="Unique slug of the target article.",
            )
        ],
        request=CommentCreateSerializer,
        responses={
            201: mutation_response(
                "CreateCommentResponse",
                CommentCreateSerializer(),
            ),
            400: mutation_error_response("CreateCommentError"),
            404: MessageSerializer,
        },
    )
    def post(self, request, slug):

        try:
            article = Article.objects.get(
                slug=slug,
                status=ArticleStatus.PUBLISHED,
            )

            ser = CommentCreateSerializer(data=request.data)

            if ser.is_valid():
                ser.save(
                    author=request.user,
                    article=article,
                )

                return success_response(
                    "دیدگاه با موفقیت ثبت شد",
                    ser.data,
                    status.HTTP_201_CREATED,
                )

            return error_response(
                "اطلاعات وارد شده نامعتبر است",
                ser.errors,
                status.HTTP_400_BAD_REQUEST,
            )

        except Article.DoesNotExist:
            return not_found_response("مقاله یافت نشد")


class CommentListApiView(APIView):
    permission_classes = [IsAdminUser]

    @extend_schema(
        summary="Retrieve Comment List",
        description=(
            "Retrieve a list of all comments submitted across articles. "
            "This endpoint is restricted to authenticated administrators."
        ),
        tags=["Comment"],
        responses={
            200: CommentListSerializer(many=True),
        },
    )
    def get(self, request):

        comments = Comment.objects.all()

        ser = CommentListSerializer(
            instance=comments,
            many=True,
        )

        return Response(
            ser.data,
            status=status.HTTP_200_OK,
        )


class CommentDetailApiView(APIView):
    permission_classes = [IsAdminUser]

    @extend_schema(
        summary="Retrieve Comment Details",
        description=(
            "Retrieve detailed information about a specific comment "
            "using its ID. Only authenticated administrators can access this endpoint."
        ),
        tags=["Comment"],
        parameters=[
            OpenApiParameter(
                name="id",
                type=int,
                location=OpenApiParameter.PATH,
                required=True,
                description="Unique ID of the comment.",
            )
        ],
        responses={
            200: CommentDetailSerializer,
            404: MessageSerializer,
        },
    )
    def get(self, request, id):

        try:
            comment = Comment.objects.get(id=id)

            ser = CommentDetailSerializer(
                instance=comment,
            )

            return Response(
                ser.data,
                status=status.HTTP_200_OK,
            )

        except Comment.DoesNotExist:
            return not_found_response("کامنت یافت نشد")


class CommentUpdateApiView(APIView):
    permission_classes = [IsAdminUser]

    @extend_schema(
        summary="Update Comment",
        description=(
            "Update an existing comment using its ID. "
            "Administrators can modify comment information, including "
            "its content and moderation status."
        ),
        tags=["Comment"],
        parameters=[
            OpenApiParameter(
                name="id",
                type=int,
                location=OpenApiParameter.PATH,
                required=True,
                description="Unique ID of the comment.",
            )
        ],
        request=CommentDetailSerializer,
        responses={
            200: mutation_response(
                "UpdateCommentResponse",
                CommentDetailSerializer(),
            ),
            400: mutation_error_response("UpdateCommentError"),
            404: MessageSerializer,
        },
    )
    def put(self, request, id):

        try:
            comment = Comment.objects.get(id=id)

            ser = CommentDetailSerializer(
                instance=comment,
                data=request.data,
                partial=True,
            )

            if ser.is_valid():
                ser.save()

                return success_response(
                    "کامنت با موفقیت ویرایش شد",
                    ser.data,
                    status.HTTP_200_OK,
                )

            return error_response(
                "اطلاعات وارد شده نامعتبر است",
                ser.errors,
                status.HTTP_400_BAD_REQUEST,
            )

        except Comment.DoesNotExist:
            return not_found_response("کامنت یافت نشد")


class CommentDeleteApiView(APIView):
    permission_classes = [IsAdminUser]

    @extend_schema(
        summary="Delete Comment",
        description=(
            "Permanently delete an existing comment using its ID. "
            "Only authenticated administrators can access this endpoint."
        ),
        tags=["Comment"],
        parameters=[
            OpenApiParameter(
                name="id",
                type=int,
                location=OpenApiParameter.PATH,
                required=True,
                description="Unique ID of the comment.",
            )
        ],
        responses={
            204: None,
            404: MessageSerializer,
        },
    )
    def delete(self, request, id):

        try:
            comment = Comment.objects.get(id=id)
            comment.delete()

            return Response(
                status=status.HTTP_204_NO_CONTENT,
            )

        except Comment.DoesNotExist:
            return not_found_response("کامنت یافت نشد")