from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('calibracion/', views.calibracion, name='calibracion'),
    path('historial/', views.historial, name='historial'),
    path('componentes/', views.componentes, name='componentes'),  # Ruta para listar/agregar componentes
    path('componentes/eliminar/<int:pk>/', views.eliminar_componente, name='eliminar_componente'),
    path('circuito/', views.circuito, name='circuito'),
    path('presentacion/', views.presentacion, name='presentacion'),
    path('presentacion/eliminar/<int:pk>/', views.eliminar_presentacion, name='eliminar_presentacion'),
    path('api/conteos/', views.conteo_componentes_presentaciones, name='conteo_componentes_presentaciones'),
    path('toggle/', views.toggle, name='toggle'),
    path('calibracion/', views.calibracion, name='calibracion'),
    path('calibracion/editar/', views.editar_calibracion, name='editar_calibracion'),
    path("historial/", views.historial, name="historial"),
]