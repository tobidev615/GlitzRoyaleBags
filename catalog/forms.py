from django import forms
from django.forms import inlineformset_factory
from django.core.exceptions import ValidationError
from .models import Product, ProductImage, ProductVideo, Collection


class ProductForm(forms.ModelForm):
    collection = forms.ModelChoiceField(
        queryset=Collection.objects.all().order_by('name'),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    class Meta:
        model = Product
        fields = [
            'category',
            'name',
            'slug',
            'description',
            'price',
            'available',
            'stock',
            'image',
        ]
        widgets = {
            'category': forms.Select(attrs={'class': 'form-select'}),
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'slug': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'stock': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Checkbox style for available
        self.fields['available'].widget = forms.CheckboxInput(attrs={'class': 'form-check-input'})
        # If editing, preselect the first existing collection
        instance = kwargs.get('instance') or getattr(self, 'instance', None)
        if instance and getattr(instance, 'pk', None):
            first = instance.collections.first()
            if first:
                self.fields['collection'].initial = first


class ProductImageForm(forms.ModelForm):
    MAX_MB = 5

    class Meta:
        model = ProductImage
        fields = ['image', 'alt_text']
        widgets = {
            'image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'alt_text': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def clean_image(self):
        img = self.cleaned_data.get('image')
        if not img:
            return img
        if img.size > self.MAX_MB * 1024 * 1024:
            raise ValidationError(f"Image too large. Max {self.MAX_MB}MB")
        allowed = ('.jpg', '.jpeg', '.png', '.gif', '.webp')
        if img.name:
            name = img.name.lower()
            if not name.endswith(allowed):
                raise ValidationError("Unsupported image type.")
        return img


ProductImageFormSet = inlineformset_factory(
    parent_model=Product,
    model=ProductImage,
    form=ProductImageForm,
    fields=['image', 'alt_text'],
    extra=3,
    can_delete=True
)


class ProductVideoForm(forms.ModelForm):
    MAX_MB = 50

    class Meta:
        model = ProductVideo
        fields = ['file', 'title']
        widgets = {
            'file': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def clean_file(self):
        f = self.cleaned_data.get('file')
        if not f:
            return f
        if f.size > self.MAX_MB * 1024 * 1024:
            raise ValidationError(f"Video too large. Max {self.MAX_MB}MB")
        allowed = ('.mp4', '.webm', '.ogg')
        if f.name and not f.name.lower().endswith(allowed):
            raise ValidationError("Unsupported video type.")
        return f


ProductVideoFormSet = inlineformset_factory(
    parent_model=Product,
    model=ProductVideo,
    form=ProductVideoForm,
    fields=['file', 'title'],
    extra=2,
    can_delete=True
)
