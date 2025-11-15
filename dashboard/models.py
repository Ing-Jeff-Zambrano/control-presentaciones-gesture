from django.db import models

class Presentacion(models.Model):
    archivo = models.FileField(upload_to='presentaciones/')
    fecha_subida = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.archivo.name
    
class Componente(models.Model):
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True)
    imagen = models.ImageField(upload_to='componentes/', blank=True, null=True)

    def __str__(self):
        return self.nombre
    
class Conexion(models.Model):
    componente = models.CharField(max_length=100)
    pin = models.CharField(max_length=50)
    descripcion = models.TextField(blank=True)

    def __str__(self):
        return f"{self.componente} - {self.pin}"