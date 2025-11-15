from django import forms
from .models import Presentacion, Componente

class PresentacionForm(forms.ModelForm):
    class Meta:
        model = Presentacion
        fields = ['archivo']

class ComponenteForm(forms.ModelForm):
    class Meta:
        model = Componente
        fields = ['nombre', 'descripcion', 'imagen']
        widgets = {
            'descripcion': forms.Textarea(attrs={'rows': 3}),
        }