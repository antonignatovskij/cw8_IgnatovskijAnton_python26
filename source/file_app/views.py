from django.contrib.auth.mixins import PermissionRequiredMixin
from django.db.models.functions import Coalesce
from django.http import FileResponse, Http404, HttpResponseNotAllowed
from django.shortcuts import get_object_or_404
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from file_app.forms import FileForm, SearchForm
from file_app.models import File


class FileListView(ListView):
    model = File
    context_object_name = 'files'
    template_name = 'file_app/index.html'
    paginate_by = 10

    def get_queryset(self):
        self.form = SearchForm(self.request.GET)
        self.sort = 'asc' if self.request.GET.get('sort') == 'asc' else 'desc'
        files = super().get_queryset()

        if self.sort == 'asc':
            files = files.order_by('created_at', 'pk')
        else:
            files = files.order_by('-created_at', '-pk')

        if self.form.is_valid():
            search = self.form.cleaned_data['search'].lower()
            if search:
                return [file for file in files if search in file.description.lower()]
        return files

    def get_context_data(self, *args, **kwargs):
        context = super().get_context_data(*args, **kwargs)
        context['form'] = self.form
        context['sort'] = self.sort
        return context


class FileDetailView(DetailView):
    model = File
    context_object_name = 'file'
    template_name = 'file_app/detail.html'


class FileDownloadView(View):
    def get(self, request, pk):
        file = get_object_or_404(File, pk=pk)
        try:
            stream = file.file.open('rb')
        except (ValueError, FileNotFoundError):
            raise Http404('Файл не найден')
        response = FileResponse(stream, as_attachment=True)
        File.objects.filter(pk=pk).update(downloads_counter=Coalesce('downloads_counter', 0) + 1)
        return response


class FileCreateView(CreateView):
    model = File
    form_class = FileForm
    template_name = 'file_app/create.html'

    def form_valid(self, form):
        if self.request.user.is_authenticated:
            form.instance.author = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('file_app:file_detail', kwargs={'pk': self.object.pk})


class FileUpdateView(PermissionRequiredMixin, UpdateView):
    model = File
    form_class = FileForm
    template_name = 'file_app/update.html'
    permission_required = 'file_app.edit'

    def has_permission(self):
        return super().has_permission() or self.get_object().author == self.request.user

    def get_success_url(self):
        return reverse('file_app:file_detail', kwargs={'pk': self.object.pk})


class FileDeleteView(PermissionRequiredMixin, DeleteView):
    model = File
    success_url = reverse_lazy('file_app:file_list')
    template_name = 'file_app/delete.html'
    permission_required = 'file_app.delete'

    def has_permission(self):
        return super().has_permission() or self.get_object().author == self.request.user
