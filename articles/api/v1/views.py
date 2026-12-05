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
from .serializers import ArticleListSerializer, ArticleDetailSerializer, ArticleCreateSerializer, TagSerializer
from articles.models import Article, ArticleStatus, Tag, Category
from django.db.models import Q
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import IsAuthenticated, IsAdminUser


class ArticleListAPIView(APIView):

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

        articles = Article.objects.filter(status = ArticleStatus.PUBLISHED)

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

        serializer = ArticleListSerializer(result, many=True, context={"request": request})

        return paginator.get_paginated_response(serializer.data)


class ArticleDetailAPIView(APIView):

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
            article = Article.objects.get(slug=slug, status = ArticleStatus.PUBLISHED)
        except Article.DoesNotExist:
            return Response(
                Message("error", "مقاله ای وجود ندارد").show_message(),
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = ArticleDetailSerializer(article, context={"request": request})
        return Response(serializer.data, status=status.HTTP_200_OK)







class ArticleCreateAPIView(APIView):
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [IsAuthenticated, IsAdminUser]

    @extend_schema(
        tags=['Article', ],
        request=ArticleCreateSerializer,
        responses={201: ArticleCreateSerializer},
    )
    def post(self, request):
        serializer = ArticleCreateSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save(author = request.user)
            return Response(serializer.data, status=201)

        return Response(serializer.errors, status=400)
    

class TagListApiView(APIView):
    @extend_schema(
            responses={
                200:TagSerializer
            }
        )
    def get(self, request):
        tags = Tag.objects.all()
        ser = TagSerializer(instance = tags, many = True)
        return Response(ser.data, status=status.HTTP_200_OK)
    


class TagCreateApiView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUser]
    @extend_schema(
            responses={
                201:TagSerializer
                
            },
            request=TagSerializer
        )
    
    def post(self, request):
        ser = TagSerializer(data = request.data)
        if ser.is_valid():
            ser.save()
            return Response(ser.data, status=status.HTTP_201_CREATED)
        else:
            return Response(Message('error', 'تمامی قسمت ها باید به درستی پر شوند').show_message(), status=status.HTTP_400_BAD_REQUEST)




