from rest_framework import serializers
from .models import Topic, Post,Comment,AnalysisResult

class CommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        fields = ['id','external_id','author','body','score','created_utc','sentiment_score']

class PostSerializer(serializers.ModelSerializer):
    comments = CommentSerializer(many=True , read_only = True)
    class Meta:
        model = Post 
        fields = ['id', 'source', 'external_id', 'title', 'author', 'url',
                   'score', 'num_comments', 'created_utc', 'fetched_at', 'comments']


class AnalysisResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = AnalysisResult
        fields = ['avg_sentiment', 'positive_pct', 'negative_pct', 'neutral_pct',
                   'top_keywords', 'clusters', 'influence_factors', 'created_at']

class TopicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Topic
        fields = ['id', 'query', 'status', 'created_at', 'updated_at']
        read_only_fields = ['id', 'status', 'created_at', 'updated_at']

class TopicDetailSerializer(serializers.ModelSerializer):
    posts = PostSerializer(many=True,read_only = True)
    analysis = AnalysisResultSerializer(read_only = True)
    class Meta:
        model = Topic
        fields = ['id', 'query', 'status', 'created_at', 'updated_at', 'posts', 'analysis']