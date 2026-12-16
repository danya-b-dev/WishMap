from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard_view, name="dashboard"),
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("profile/", views.profile_view, name="profile"),
    path("profile/delete/", views.delete_account_view, name="delete_account"),

    path("maps/create/", views.create_map_view, name="create_map"),
    path("maps/<int:map_id>/", views.map_editor_view, name="map_editor"),
    path("maps/<int:map_id>/delete/", views.delete_map_view, name="delete_map"),

    path("maps/<int:map_id>/cards/create/", views.create_card_view, name="create_card"),
    path("cards/<int:card_id>/transform/", views.transform_card_api, name="transform_card"),
    path("cards/<int:card_id>/delete/", views.delete_card_view, name="delete_card"),

    path("cards/<int:card_id>/detail/", views.card_detail_api, name="card_detail_api"),
    path("cards/<int:card_id>/status/", views.update_card_status_api, name="update_card_status_api"),
    path("cards/<int:card_id>/steps/create/", views.create_step_api, name="create_step_api"),
    path("steps/<int:step_id>/update/", views.update_step_api, name="update_step_api"),
    path("steps/<int:step_id>/delete/", views.delete_step_api, name="delete_step_api"),

    path("cards/<int:card_id>/ai/steps/", views.ai_suggest_steps_api, name="ai_suggest_steps_api"),
    path("cards/<int:card_id>/ai/smart/", views.ai_smart_goal_api, name="ai_smart_goal_api"),
    path("cards/<int:card_id>/update-text/", views.ai_update_card_text_api, name="ai_update_card_text_api"),
    path("ai/generate-images/", views.ai_generate_images_api, name="ai_generate_images_api"),
    path("cards/<int:card_id>/ai/set-image/", views.ai_set_card_image_api, name="ai_set_card_image_api"),

    path("tracker/", views.tracker_view, name="tracker"),
    path("stats/", views.stats_view, name="stats"),

    path("maps/<int:map_id>/background/", views.update_map_bg_api, name="update_map_bg_api"),
    path("staff/", views.staff_dashboard_view, name="staff_dashboard"),
    path("staff/users/<int:user_id>/toggle/", views.staff_toggle_user_view, name="staff_toggle_user"),
]