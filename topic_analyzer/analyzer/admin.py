from django.contrib import admin
from .models import Topic, Post, Comment,TopicPost, AnalysisResult

admin.site.register(Topic)
@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ['source', 'external_id', 'title', 'score', 'fetched_at']
    search_fields = ['external_id', 'title']
    list_filter = ['source']
admin.site.register(Comment)
admin.site.register(AnalysisResult)
admin.site.register(TopicPost)