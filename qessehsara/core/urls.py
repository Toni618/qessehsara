from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("stories/", views.story_list, name="stories"),
    path("stories/<int:pk>/", views.story_detail, name="story"),
    path("register/", views.register, name="register"),
    path("verify/", views.verify, name="verify"),
    path("verify/resend/", views.resend_otp, name="resend_otp"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("panel/", views.panel, name="panel"),
    path("panel/generate/", views.panel_generate, name="panel_generate"),
    path("panel/delete/<int:pk>/", views.panel_delete, name="panel_delete"),
    path("audio/story/<int:pk>/", views.story_audio, name="story_audio"),
    path("audio/song/<int:pk>/", views.song_audio, name="song_audio"),
    path("audio/music/<slug:style>/", views.music_file, name="music_file"),
]
