from django.db import models
from django.contrib.auth.models import User
import uuid
# Create your models here.

class Topic(models.Model):
    STATUS_CHOICES = [
        ('pending','Pending'),
        ('crawling','Crawling'),
        ('analyzing','Analyzing'),
        ('completed','Completed'),
        ('failed','Failed'),
    ]
    
    id = models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    query = models.CharField(max_length=255)
    status = models.CharField(max_length=20,choices = STATUS_CHOICES,default='pending')
    posts = models.ManyToManyField('Post', through='TopicPost', related_name='topics')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    user = models.ForeignKey(User, related_name='topics', on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.query} ({self.status})"

class Post(models.Model):
    SOURCE_CHOICES = [
        ('reddit','Reddit'),
        ('hackernews','Hacker News'),
    ]

    id = models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    source = models.CharField(max_length=20,choices=SOURCE_CHOICES)
    external_id = models.CharField(max_length=255)
    title = models.TextField()
    author = models.CharField(max_length=255,blank=True,null=True)
    url = models.URLField(max_length=1000,blank=True,null = True)
    score = models.IntegerField(default=0)
    num_comments = models.IntegerField(default=0)
    created_utc = models.DateTimeField(null=True,blank=True)
    fetched_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('source','external_id')
    
    def __str__(self):
        return f"[{self.source}] {self.title[:50]}"

class TopicPost(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    topic = models.ForeignKey(Topic,related_name = 'topic_posts',on_delete=models.CASCADE)
    post = models.ForeignKey(Post,related_name='topic_links',on_delete=models.CASCADE)
    matched_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('topic','post')
    
class Comment(models.Model):
    id = models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    post = models.ForeignKey(Post,related_name='comments',on_delete=models.CASCADE)
    external_id = models.CharField(max_length=255)
    author = models.CharField(max_length=255,blank=True,null=True)
    body = models.TextField()
    score = models.IntegerField(default=0)
    created_utc = models.DateTimeField(null=True,blank=True)
    sentiment_score = models.FloatField(null=True, blank=True)

    class Meta:
        unique_together = ('post','external_id')
    def __str__(self):
        return self.body[:50]
    

class AnalysisResult(models.Model):
    id = models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    topic = models.OneToOneField(Topic,related_name='analysis',on_delete=models.CASCADE)
    avg_sentiment = models.FloatField(null=True,blank=True)
    positive_pct = models.FloatField(null=True,blank=True)
    negative_pct = models.FloatField(null=True,blank=True)
    neutral_pct = models.FloatField(null=True,blank=True)

    top_keywords = models.JSONField(default=list)
    clusters = models.JSONField(default=list)
    influence_factors = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Analysis for {self.topic.query}"
