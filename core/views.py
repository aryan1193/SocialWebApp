from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.decorators import login_required
from .models import Post, Follow, Profile, Like, Comment, Notification
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404
from django.core.files.storage import FileSystemStorage
from django.db.models import Q
from django.http import HttpResponseRedirect
from django.urls import reverse
from .models import Like
from django.views.decorators.http import require_POST
from django.views.decorators.http import require_GET
from django.http import JsonResponse
import re

# Create your views here.

def signup_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('feed')
    else:
        form = UserCreationForm()
    return render(request, 'signup.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('feed')
    else:
        form = AuthenticationForm()
    return render(request, 'login.html', {'form': form})

def logout_view(request):
    logout(request)
    return redirect('login')

@login_required
def create_post(request):
    if request.method == 'POST' and request.FILES.get('image'):
        image = request.FILES['image']
        caption = request.POST.get('caption', '')
        post = Post.objects.create(user=request.user, image=image, caption=caption)
        # Notify tagged users in caption
        tagged_usernames = set(re.findall(r'@([\w.-]+)', caption))
        for username in tagged_usernames:
            try:
                tagged_user = User.objects.get(username=username)
                if tagged_user != request.user:
                    Notification.objects.create(
                        user=tagged_user,
                        message=f"You were mentioned by {request.user.username} in a post caption.",
                        url=f"/profile/{request.user.username}/"
                    )
            except User.DoesNotExist:
                continue
        return redirect('feed')
    return render(request, 'create_post.html')

@login_required
def profile_view(request, username):
    user_profile = get_object_or_404(User, username=username)
    posts = Post.objects.filter(user=user_profile).order_by('-created_at')
    is_following = False
    if request.user.is_authenticated and request.user != user_profile:
        is_following = Follow.objects.filter(follower=request.user, following=user_profile).exists()
    followers_count = Follow.objects.filter(following=user_profile).count()
    following_count = Follow.objects.filter(follower=user_profile).count()
    return render(request, 'profile.html', {
        'user_profile': user_profile,
        'posts': posts,
        'is_following': is_following,
        'followers_count': followers_count,
        'following_count': following_count,
    })

@login_required
def follow_toggle(request, username):
    user_to_follow = get_object_or_404(User, username=username)
    follow, created = Follow.objects.get_or_create(follower=request.user, following=user_to_follow)
    if not created:
        follow.delete()
    return redirect('profile', username=username)

@login_required
def notifications_view(request):
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    # Mark all as read
    notifications.filter(is_read=False).update(is_read=True)
    return render(request, 'notifications.html', {'notifications': notifications})

@login_required
def unread_notification_count(request):
    count = Notification.objects.filter(user=request.user, is_read=False).count()
    return JsonResponse({'unread_count': count})

@login_required
def like_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    like, created = Like.objects.get_or_create(user=request.user, post=post)
    if not created:
        like.delete()
    else:
        if post.user != request.user:
            Notification.objects.create(
                user=post.user,
                message=f"{request.user.username} liked your post.",
                url=f"/profile/{request.user.username}/"
            )
    return HttpResponseRedirect(request.META.get('HTTP_REFERER', reverse('feed')))

@require_POST
@login_required
def comment_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    text = request.POST.get('comment', '').strip()
    if text:
        comment = Comment.objects.create(user=request.user, post=post, text=text)
        # Notify post owner
        if post.user != request.user:
            Notification.objects.create(
                user=post.user,
                message=f"{request.user.username} commented on your post.",
                url=f"/profile/{request.user.username}/"
            )
        # Notify tagged users
        tagged_usernames = set(re.findall(r'@([\w.-]+)', text))
        for username in tagged_usernames:
            try:
                tagged_user = User.objects.get(username=username)
                if tagged_user != request.user and tagged_user != post.user:
                    Notification.objects.create(
                        user=tagged_user,
                        message=f"You were mentioned by {request.user.username} in a comment.",
                        url=f"/profile/{request.user.username}/"
                    )
            except User.DoesNotExist:
                continue
    return HttpResponseRedirect(request.META.get('HTTP_REFERER', reverse('feed')))

@login_required
def delete_post(request, post_id):
    post = get_object_or_404(Post, id=post_id, user=request.user)
    if request.method == 'POST':
        post.delete()
        return redirect('feed')
    return render(request, 'delete_post_confirm.html', {'post': post})

@login_required
def delete_comment(request, comment_id):
    comment = get_object_or_404(Comment, id=comment_id, user=request.user)
    if request.method == 'POST':
        comment.delete()
        return redirect(request.META.get('HTTP_REFERER', 'feed'))
    return render(request, 'delete_comment_confirm.html', {'comment': comment})

@login_required
def feed(request):
    following_users = Follow.objects.filter(follower=request.user).values_list('following', flat=True)
    posts = Post.objects.filter(user__in=list(following_users) + [request.user.id]).order_by('-created_at').prefetch_related('comments', 'likes')
    liked_post_ids = set(Like.objects.filter(user=request.user, post__in=posts).values_list('post_id', flat=True))
    comments_by_post = {}
    for post in posts:
        comments_by_post[post.id] = post.comments.select_related('user').order_by('created_at')
    return render(request, 'feed.html', {'posts': posts, 'liked_post_ids': liked_post_ids, 'comments_by_post': comments_by_post})

@login_required
def user_search(request):
    query = request.GET.get('q', '')
    users = []
    if query:
        users = User.objects.filter(Q(username__icontains=query))
    return render(request, 'user_search.html', {'users': users, 'query': query})
