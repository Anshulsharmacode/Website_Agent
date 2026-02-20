from django.urls import path
from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("kill_docker", views.kill_docker_containers, name="kill_docker_containers"),
    path("list_runs", views.list_runs, name="list_runs"),
    path("start_run", views.start_run, name="start_run"),
    path("run/<str:run_id>", views.get_run_status, name="get_run_status"),
    path("run/<str:run_id>/message", views.send_message, name="send_message"),
    path("run/<str:run_id>/pause", views.pause_run, name="pause_run"),
    path("run/<str:run_id>/resume", views.resume_run, name="resume_run"),
    path("run/<str:run_id>/stop", views.stop_run, name="stop_run"),
    path("shutdown", views.shutdown_server, name="shutdown_server"),
]
