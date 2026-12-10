from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from drf_spectacular.utils import (
    extend_schema,
    OpenApiParameter,
    inline_serializer,
)
from rest_framework import serializers
from core.serializers import MessageSerializer, Message
from rest_framework.pagination import LimitOffsetPagination
from .serializers import (
    ArticleListSerializer,
    ArticleDetailSerializer,
    ArticleCreateSerializer,
    TagSerializer,
    CategorySerializer,
    CommentCreateSerializer,
    CommentListSerializer,
    CommentDetailSerializer
)
from articles.models import Article, ArticleStatus, Tag, Category, Comment
from django.db.models import Q
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import IsAuthenticated, IsAdminUser


class ArticleListApiView(APIView):

    @extend_schema(
        summary="Article List",
        tags=["Article"],
        parameters=[
            OpenApiParameter(
                name="search",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Search articles by title",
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

        articles = Article.objects.filter(status=ArticleStatus.PUBLISHED)

        search = request.query_params.get("search")

        if search is not None and not search.strip():
            return Response(
                Message("error", "عبارت جستجو نمی‌تواند خالی باشد").show_message(),
                status=status.HTTP_400_BAD_REQUEST,
            )

        if search:
            articles = articles.filter(
                Q(title__icontains=search) | Q(content__icontains=search)
            )

        paginator = LimitOffsetPagination()

        result = paginator.paginate_queryset(articles, request, view=self)

        serializer = ArticleListSerializer(
            result, many=True, context={"request": request}
        )

        return paginator.get_paginated_response(serializer.data)


class ArticleDetailApiView(APIView):

    @extend_schema(
        summary="Article Detail",
        tags=["Article"],
        parameters=[
            OpenApiParameter(
                name="slug",
                type=str,
                location=OpenApiParameter.PATH,
                required=True,
                description="Article slug",
            )
        ],
        responses={
            200: ArticleDetailSerializer,
            404: MessageSerializer,
        },
    )
    def get(self, request, slug):
        try:
            article = Article.objects.get(slug=slug, status=ArticleStatus.PUBLISHED)
            serializer = ArticleDetailSerializer(article, context={"request": request})
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Article.DoesNotExist:
            return Response(
                Message("error", "مقاله ای وجود ندارد").show_message(),
                status=status.HTTP_404_NOT_FOUND,
            )


class ArticleUpdateApiView(APIView):
    permission_classes = [IsAdminUser, ]

    @extend_schema(
        summary="Article Update",
        tags=["Article"],
        request=ArticleCreateSerializer,
        responses={
            200: ArticleCreateSerializer,
            400: MessageSerializer,
            404: MessageSerializer,
        },
    )
    def put(self, request, slug):
        try:
            article = Article.objects.get(slug=slug)
            ser = ArticleCreateSerializer(
                instance=article, data=request.data, partial=True
            )
            if ser.is_valid():
                ser.save()
                return Response(ser.data, status=status.HTTP_200_OK)
            return Response(
                Message("error", "تمامی قسمت ها باید به درستی پدر شوند").show_message(),
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Article.DoesNotExist:
            return Response(
                Message("error", "مقاله ای وجود ندارد").show_message(),
                status=status.HTTP_404_NOT_FOUND,
            )


class ArticleCreateApiView(APIView):
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [IsAuthenticated, IsAdminUser]

    @extend_schema(
        tags=[
            "Article",
        ],
        request=ArticleCreateSerializer,
        responses={201: ArticleCreateSerializer},
    )
    def post(self, request):
        serializer = ArticleCreateSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save(author=request.user)
            return Response(serializer.data, status=201)

        return Response(serializer.errors, status=400)


class ArticleDeleteApiView(APIView):
    permission_classes = [
        IsAdminUser,
    ]

    @extend_schema(
        summary="Article Delete",
        tags=["Article"],
        responses={204: MessageSerializer, 404: MessageSerializer},
    )
    def delete(self, request, slug):
        try:
            article = Article.objects.get(slug=slug)
            article.delete()
            return Response(
                Message("success", "مقاله با موفقیت حذف شد").show_message(),
                status=status.HTTP_204_NO_CONTENT,
            )
        except Article.DoesNotExist:
            return Response(
                Message("error", "مقاله یافت نشد").show_message(),
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response()


class TagListApiView(APIView):
    @extend_schema(summary="Get All Tags", tags=["Tag"], responses={200: TagSerializer})
    def get(self, request):
        tags = Tag.objects.all()
        ser = TagSerializer(instance=tags, many=True)
        return Response(ser.data, status=status.HTTP_200_OK)


class TagCreateApiView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUser]

    @extend_schema(
        summary="Create Tag",
        tags=["Tag"],
        responses={201: TagSerializer},
        request=TagSerializer,
    )
    def post(self, request):
        ser = TagSerializer(data=request.data)
        if ser.is_valid():
            ser.save()
            return Response(ser.data, status=status.HTTP_201_CREATED)
        else:
            return Response(
                Message("error", "تمامی قسمت ها باید به درستی پر شوند").show_message(),
                status=status.HTTP_400_BAD_REQUEST,
            )


class TagDetailApiView(APIView):
    @extend_schema(
        summary="Tag Detail",
        tags=["Tag"],
        responses={
            200: TagSerializer,
            404: MessageSerializer,
        },
    )
    def get(self, request, id):
        try:
            tag = Tag.objects.get(id=id)
            ser = TagSerializer(instance=tag)
            return Response(ser.data, status=status.HTTP_200_OK)
        except Tag.DoesNotExist:
            return Response(
                Message("error", "تگ یافت نشد").show_message(),
                status=status.HTTP_404_NOT_FOUND,
            )


class TagUpdateApiView(APIView):
    permission_classes = [
        IsAdminUser,
    ]

    @extend_schema(
        summary="Tag Update",
        tags=["Tag"],
        request=TagSerializer,
        responses={
            200: TagSerializer,
            400: MessageSerializer,
            404: MessageSerializer,
        },
    )
    def put(self, request, id):
        try:
            tag = Tag.objects.get(id=id)
            ser = TagSerializer(instance=tag, data=request.data, partial=True)
            if ser.is_valid():
                ser.save()
                return Response(ser.data)
            else:
                return Response(
                    Message("error", "اطلاعات وارد شده نامعتبر میباشد").show_message(),
                    status=status.HTTP_400_BAD_REQUEST,
                )
        except Tag.DoesNotExist:
            return Response(
                Message("error", "تگ یافت نشد").show_message(),
                status=status.HTTP_404_NOT_FOUND,
            )


class TagDeleteApiView(APIView):
    permission_classes = [
        IsAdminUser,
    ]

    @extend_schema(
        summary="Tag Delete",
        tags=["Tag"],
        responses={
            204: MessageSerializer,
            404: MessageSerializer,
        },
    )
    def delete(self, request, id):
        try:
            tag = Tag.objects.get(id=id)
            tag.delete()
            return Response(
                Message("success", "تگ با موفقیت حذف شد").show_message(),
                status=status.HTTP_204_NO_CONTENT,
            )
        except Tag.DoesNotExist:
            return Response(
                Message("error", "تگ یافت نشد").show_message(),
                status=status.HTTP_404_NOT_FOUND,
            )


class CategoryListApiView(APIView):
    @extend_schema(
        summary="Get All Category",
        tags=["Category"],
        responses={200: CategorySerializer},
    )
    def get(self, request):
        cats = Category.objects.all()
        ser = CategorySerializer(instance=cats, many=True)
        return Response(ser.data, status=status.HTTP_200_OK)


class CategoryDetailApiView(APIView):
    @extend_schema(
        summary="Category Detail",
        tags=["Category"],
        responses={200: CategorySerializer, 404: MessageSerializer},
    )
    def get(self, request, slug):
        try:
            cat = Category.objects.get(slug=slug)
            ser = CategorySerializer(instance=cat)
            return Response(ser.data, status=status.HTTP_200_OK)
        except Category.DoesNotExist:
            return Response(
                Message("error", "دسته بندی یافت نشد").show_message(),
                status=status.HTTP_404_NOT_FOUND,
            )


class CategoryCreateApiView(APIView):
    permission_classes = [
        IsAdminUser,
    ]

    @extend_schema(
        summary="Category Create",
        tags=["Category"],
        request=CategorySerializer,
        responses={201: CategorySerializer, 400: MessageSerializer},
    )
    def post(self, request):
        ser = CategorySerializer(data=request.data)
        if ser.is_valid():
            ser.save()
            return Response(ser.data, status=status.HTTP_201_CREATED)
        return Response(
            Message("error", "تمامی قسمت ها باید به درستی پر شوند").show_message(),
            status=status.HTTP_400_BAD_REQUEST,
        )


class CategoryUpdateApiView(APIView):
    permission_classes = [
        IsAdminUser,
    ]

    @extend_schema(
        summary="Category Update",
        tags=["Category"],
        request=CategorySerializer,
        responses={
            200: CategorySerializer,
            400: MessageSerializer,
            404: MessageSerializer,
        },
    )
    def put(self, request, slug):
        try:
            cat = Category.objects.get(slug=slug)
            ser = CategorySerializer(instance=cat, data=request.data, partial=True)
            if ser.is_valid():
                ser.save()
                return Response(ser.data, status=status.HTTP_200_OK)
            return Response(
                Message("error", "تمامی قسمت ها باید به درستی پر شوند").show_message(),
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Category.DoesNotExist:
            return Response(
                Message("error", "دسته بندی یافت نشد").show_message(),
                status=status.HTTP_404_NOT_FOUND,
            )


class CategoryDeleteApiView(APIView):
    permission_classes = [
        IsAdminUser,
    ]

    @extend_schema(
        summary="Category Delete",
        tags=["Category"],
        responses={204: MessageSerializer, 404: MessageSerializer},
    )
    def delete(self, request, slug):
        try:
            cat = Category.objects.get(slug=slug)
            cat.delete()
            return Response(
                Message("success", "دسته بندی با موفقیت حذف شد").show_message(),
                status=status.HTTP_204_NO_CONTENT,
            )
        except Category.DoesNotExist:
            return Response(
                Message("error", "دسته بندی یافت نشد").show_message(),
                status=status.HTTP_404_NOT_FOUND,
            )



class CommentCreateApiView(APIView):
    permission_classes = [IsAuthenticated, ]
    @extend_schema(
            summary='Comment Create',
            tags=['Comment'],
            request=CommentCreateSerializer,
            responses={
                201:CommentCreateSerializer,
                400:MessageSerializer,
                404:MessageSerializer
            }
    )
    def post(self, request, slug):
        try:
            article = Article.objects.get(slug = slug, status = ArticleStatus.PUBLISHED)
            ser = CommentCreateSerializer(data = request.data)
            if ser.is_valid():
                ser.save(author = request.user, article = article)
                return Response(ser.data, status=status.HTTP_201_CREATED)
            return Response(Message('error', 'تمامی قسمت ها باید به درستی پر شوند'), status=status.HTTP_400_BAD_REQUEST)
        except Article.DoesNotExist:
            return Response(Message('error', 'مقاله یافت نشد').show_message(), status=status.HTTP_404_NOT_FOUND)



class CommentListApiView(APIView):
    permission_classes = [IsAdminUser]
    @extend_schema(
            summary='Get Comment List',
            tags=['Comment'],
            responses={
                200:CommentListSerializer
            }
    )
    def get(self, request):
        comments = Comment.objects.all()
        ser = CommentListSerializer(instance = comments, many = True)
        return Response(ser.data, status=status.HTTP_200_OK)
    

class CommentDetailApiView(APIView):
    permission_classes = [IsAdminUser, ]
    @extend_schema(
            summary='Comment Detail',
            tags=['Comment'],
            responses={
                200:CommentDetailSerializer,
                404:MessageSerializer
            }
    )
    def get(self, request, id):
        try:
            comment = Comment.objects.get(id = id)
            ser = CommentDetailSerializer(instance = comment)
            return Response(ser.data, status=status.HTTP_200_OK)
        except Comment.DoesNotExist:
            return Response(Message('error', 'کامنت یافت نشد').show_message(), status=status.HTTP_404_NOT_FOUND)
        

class CommentUpdateApiView(APIView):
    permission_classes = [IsAdminUser, ]
    @extend_schema(
            summary='Comment Update',
            tags=['Comment'],
            request=CommentDetailSerializer,
            responses={
                200:CommentDetailSerializer,
                400:MessageSerializer,
                404:MessageSerializer
            }
    )
    def put(self, request, id):
        try:
            comment = Comment.objects.get(id = id)
            ser = CommentDetailSerializer(instance = comment, data = request.data, partial = True)
            if ser.is_valid():
                ser.save()
                return Response(ser.data, status=status.HTTP_200_OK)
            return Response(Message('error', 'تمامی قسمت ها باید به درستی پر شوند').show_message(), status=status.HTTP_400_BAD_REQUEST)
        except Comment.DoesNotExist:
            return Response(Message('error', 'کامنت یافت نشد').show_message(), status=status.HTTP_404_NOT_FOUND)
        


class CommentDeleteApiView(APIView):
    permission_classes = [IsAdminUser, ]
    @extend_schema(
            summary='Comment Delete',
            tags=['Comment'],
            responses={
                204:MessageSerializer,
                404:MessageSerializer
            }
    )
    def delete(self, request, id):
        try:
            comment = Comment.objects.get(id = id)
            comment.delete()
            return Response(Message('success', 'کامنت با موفقیت حذف شد'), status=status.HTTP_204_NO_CONTENT)
        except Comment.DoesNotExist:
            return Response(Message('error', 'کامنت یافت نشد').show_message(), status=status.HTTP_404_NOT_FOUND)