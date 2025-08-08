from django.urls import path
from . import views

urlpatterns = [
    path('signup/', views.signup_view, name='signup'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('create/', views.create_post, name='create_post'),
    path('profile/<str:username>/', views.profile_view, name='profile'),
    path('follow/<str:username>/', views.follow_toggle, name='follow_toggle'),
    path('search/', views.user_search, name='user_search'),
    path('like/<int:post_id>/', views.like_post, name='like_post'),
    path('delete/<int:post_id>/', views.delete_post, name='delete_post'),
    path('comment/<int:post_id>/', views.comment_post, name='comment_post'),
    path('notifications/', views.notifications_view, name='notifications'),
    path('api/unread_notifications/', views.unread_notification_count, name='unread_notification_count'),
    path('delete_comment/<int:comment_id>/', views.delete_comment, name='delete_comment'),
    path('', views.feed, name='feed'),
]