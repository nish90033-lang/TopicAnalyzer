from celery import shared_task,chord
from django.utils import timezone
from .models import Topic,Post,TopicPost,Comment,AnalysisResult
from .clients.hackernews import HackerNewsClient
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from sklearn.feature_extraction.text import TfidfVectorizer
import numpy as np
from sklearn.cluster import KMeans
from django.utils.html import strip_tags

CUSTOM_STOP_WORDS = list(TfidfVectorizer(stop_words='english').get_stop_words()) + [
    'don', 'doesn', 'didn', 'isn', 'wasn', 'aren', 'wouldn', 'couldn', 'shouldn',
    'https', 'http', 'www', 'com',
]
@shared_task
def crawl_topic(topic_id):
    try:
        topic = Topic.objects.get(id=topic_id)
    except Topic.DoesNotExist:
        return f"Topic {topic_id} not found"
    
    topic.status = 'crawling'
    topic.save(update_fields=['status'])

    try:

        client = HackerNewsClient()
        posts_data = client.search_posts(topic.query,limit=25)
        post_refs = []

        for post_data in posts_data:
            post, post_created = Post.objects.update_or_create(
                source = 'hackernews',
                external_id = post_data['external_id'],
                defaults={
                    'title':post_data['title'],
                    'author':post_data['author'],
                    'url' : post_data['url'],
                    'score':post_data['score'],
                    'num_comments':post_data['num_comments'],
                    'created_utc':post_data['created_utc'],
                }
            )

            TopicPost.objects.get_or_create(topic=topic,post=post)
            post_refs.append((str(post.id),post_data['external_id']))

    except Exception as e:
        topic.status = 'failed'
        topic.save(update_fields=['status'])
        raise

    if not post_refs:
        topic.status = 'completed'
        topic.updated_at =timezone.now()
        topic.save(update_fields=['status','updated_at'])
        return f"No posts found for topic {topic_id}"
    
    header = [fetch_comments_for_post.s(post_id,external_id) for post_id,external_id in post_refs]
    chord(header)(finalize_crawl.s(topic_id))

    return f"Dispatched comment-fetch chord for {len(post_refs)} posts on topic {topic_id}"

@shared_task
def fetch_comments_for_post(post_id,external_id):
    try:
        client = HackerNewsClient()
        post = Post.objects.get(id=post_id)
        comments_data = client.get_comments(external_id)

        for comment_data in comments_data:
            Comment.objects.get_or_create(
                post=post,
                external_id = comment_data['external_id'],
                defaults={
                    'author': comment_data['author'],
                    'body': comment_data['body'],
                    'score': comment_data['score'],
                    'created_utc': comment_data['created_utc'],
                }
            )
        return {'post_id':post_id,'comments_fetched':len(comments_data),'status':'ok'}
    except Exception as e:
        return {'post_id':post_id,'comments_fetched':0,'status':'error','error':str(e)}
    
@shared_task
def finalize_crawl(results,topic_id):
    try:
        topic = Topic.objects.get(id=topic_id)
    except Topic.DoesNotExist:
        return f"Topic {topic_id} not found during finalize"
    
    failed_posts = [r for r in results if r.get('status') == 'error']
    total_comments = sum(r.get('comments_fetched',0) for r in results)
    topic.status = 'analyzing'
    topic.save(update_fields=['status'])
    analyze_topic.delay(topic_id)

    return (
    f"Crawl finished for topic {topic_id}: "
    f"{total_comments} comments fetched, "
    f"{len(failed_posts)} posts had errors. "
    f"Dispatched analysis."
    )

@shared_task
def analyze_topic(topic_id):
    try:
        topic = Topic.objects.get(id = topic_id)
    
    except Topic.DoesNotExist:
        return f"Topic {topic_id} not found during analysis"
    
    try:
        analyzer = SentimentIntensityAnalyzer()
        comments =  Comment.objects.filter(post__topics=topic)

        scores = []
        positive_count = 0
        negative_count = 0
        neutral_count = 0

        for comment in comments:
            result = analyzer.polarity_scores(comment.body)
            compound = result['compound']
            comment.sentiment_score = compound
            comment.save(update_fields=['sentiment_score'])

            scores.append(compound)

            if compound >= 0.05:
                positive_count+=1
            elif compound <= -0.05:
                negative_count +=1
            else:
                neutral_count +=1
            
        total = len(scores)
        avg_sentiment = sum(scores) / total if total>0 else None
        positive_pct = (positive_count/total * 100) if total>0 else None
        negative_pct = (negative_count/total * 100) if total>0 else None
        neutral_pct = (neutral_count/total*100) if total>0 else None

        top_keywords = extract_keywords(comments)
        clusters = cluster_posts(topic)

        AnalysisResult.objects.update_or_create(
            topic = topic,
            defaults={
                'avg_sentiment': avg_sentiment,
                'positive_pct': positive_pct,
                'negative_pct': negative_pct,
                'neutral_pct': neutral_pct,
                'top_keywords': top_keywords,
                'clusters':clusters,
            }
        )
    except Exception:
        topic.status = 'failed'
        topic.save(update_fields=['status'])
        raise
    
    topic.status = 'completed'
    topic.updated_at = timezone.now()
    topic.save(update_fields=['status','updated_at'])

    return f"Analyzed {total} comments for topic {topic_id} : avg_sentiment = {avg_sentiment}"

def extract_keywords(comments,top_n=15):
    documents = [
    strip_tags(c.body)
    for c in comments
    if c.body and c.body.strip()
]

    if len(documents)<5:
        return []
    
    vectorizer = TfidfVectorizer(
        stop_words= CUSTOM_STOP_WORDS,
        max_features=200,
        ngram_range=(1,2),
        min_df=2,
    )

    try:
        tfidf_matrix = vectorizer.fit_transform(documents)
    except ValueError:
        return []
    
    feature_names = vectorizer.get_feature_names_out()
    aggregate_scores = np.asarray(tfidf_matrix.sum(axis=0)).flatten()
    top_indices = aggregate_scores.argsort()[::-1][:top_n]

    return [
        {"term":feature_names[i],"score":round(float(aggregate_scores[i]),4)}
        for i in top_indices
    ]

def cluster_posts(topic):
    posts = Post.objects.filter(topics=topic).prefetch_related('comments')

    post_ids = []
    documents = []
    for post in posts:
        comment_text = " ".join(
    strip_tags(c.body)
    for c in post.comments.all()
    if c.body
)
        text = f"{post.title} {comment_text}".strip()
        if text:
            post_ids.append(str(post.id))
            documents.append(text)

    if len(documents)<4:
        return []
    
    vectorizer = TfidfVectorizer(
        stop_words=CUSTOM_STOP_WORDS,
        max_features=100,
        ngram_range=(1,2),
        min_df=2,
    )
    try:
        tfidf_matrix = vectorizer.fit_transform(documents)
    except ValueError:
        return []
    
    num_clusters = max(2,min(5,len(documents)//3))

    kmeans = KMeans(n_clusters=num_clusters,random_state=42,n_init=10)
    labels = kmeans.fit_predict(tfidf_matrix)
    feature_names = vectorizer.get_feature_names_out()
    clusters = []
    for cluster_id in range(num_clusters):
        member_indices = [i for i,label in enumerate(labels) if label == cluster_id]
        if not member_indices:
            continue

        centroid = kmeans.cluster_centers_[cluster_id]
        top_term_indices = centroid.argsort()[::-1][:3]
        label_terms = [feature_names[i] for i in top_term_indices]

        clusters.append({
            "cluster_id":cluster_id,
            "label" : ", ".join(label_terms),
            "post_ids":[post_ids[i] for i in member_indices],
            "size":len(member_indices),
        })
    return clusters
