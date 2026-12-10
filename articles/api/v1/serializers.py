from rest_framework import serializers
from articles.models import Article, Comment, CommentStatus, Tag, Category


class CommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        exclude = ("article", "author")


class CommentListSerializer(serializers.ModelSerializer):
    author = serializers.StringRelatedField(source="author.user_profile.fullname")
    class Meta:
        model = Comment
        exclude = ('comment', )


class CommentDetailSerializer(serializers.ModelSerializer):
    author = serializers.StringRelatedField(source="author.user_profile.fullname")
    article = serializers.StringRelatedField(read_only = True)
    class Meta:
        model = Comment
        fields = '__all__'

class CommentCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        exclude = ("article", "author", "status")

class ArticleListSerializer(serializers.ModelSerializer):
    tags = serializers.StringRelatedField(many=True)
    category = serializers.StringRelatedField()
    author = serializers.CharField(
        source="author.user_profile.fullname", read_only=True
    )
    image = serializers.SerializerMethodField()

    class Meta:
        model = Article
        exclude = ("content",)

    def get_image(self, obj):
        if obj.image:
            request = self.context.get("request")
            return (
                request.build_absolute_uri(obj.image.url) if request else obj.image.url
            )
        return None


class ArticleDetailSerializer(serializers.ModelSerializer):
    tags = serializers.StringRelatedField(many=True)
    category = serializers.StringRelatedField()
    author = serializers.CharField(
        source="author.user_profile.fullname", read_only=True
    )
    comments = serializers.SerializerMethodField()
    image = serializers.SerializerMethodField()

    class Meta:
        model = Article
        fields = "__all__"

    def get_comments(self, obj):
        comments = obj.comments.filter(status=CommentStatus.APPROVED)
        return CommentSerializer(comments, many=True).data

    def get_image(self, obj):
        if obj.image:
            request = self.context.get("request")
            return (
                request.build_absolute_uri(obj.image.url) if request else obj.image.url
            )
        return None


class ArticleCreateSerializer(serializers.ModelSerializer):
    image = serializers.ImageField()
    tags = serializers.CharField(write_only=True)

    class Meta:
        model = Article
        exclude = ("author", )

    def create(self, validated_data):
        tags = validated_data.pop("tags", "")

        article = Article.objects.create(**validated_data)

        tag_ids = [int(pk.strip()) for pk in tags.split(",") if pk.strip()]
        article.tags.set(tag_ids)

        return article


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = "__all__"


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = "__all__"
