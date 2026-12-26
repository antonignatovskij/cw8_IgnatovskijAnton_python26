from django import forms

from file_app.models import File


class FileForm(forms.ModelForm):
    class Meta:
        model = File
        fields = ('file', 'description', 'private_level')
        labels = {'private_level': 'Общий доступ'}
        widgets = {
            'file': forms.FileInput,
            'description': forms.Textarea(attrs={'rows': 4}),
        }


class SearchForm(forms.Form):
    search = forms.CharField(
        max_length=500,
        required=False,
        label='Поиск по названию файла',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Название файла'}),
    )
