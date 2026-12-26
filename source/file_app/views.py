from django.contrib.auth.mixins import PermissionRequiredMixin
from django.db.models import Q
from django.db.models.functions import Coalesce
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from file_app.forms import FileForm, SearchForm
from file_app.models import File


def accessible_files(user):
    files = File.objects.all()
    if user.has_perm('file_app.view'):
        return files

    condition = Q(private_level='COMMON')
    if user.is_authenticated:
        condition |= Q(author=user)
    return files.filter(condition)


class FileListView(ListView):
    model = File
    context_object_name = 'files'
    template_name = 'file_app/index.html'
    paginate_by = 10

    def get_queryset(self):
        self.form = SearchForm(self.request.GET)
        self.sort = 'asc' if self.request.GET.get('sort') == 'asc' else 'desc'
        files = super().get_queryset().filter(private_level='COMMON')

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


class AccessibleForMeView(ListView):
    model = File
    context_object_name = 'files'
    template_name = 'file_app/accessible.html'
    paginate_by = 10

    def get_queryset(self):
        self.form = SearchForm(self.request.GET)
        self.sort = 'asc' if self.request.GET.get('sort') == 'asc' else 'desc'
        files = accessible_files(self.request.user)

        if self.sort == 'asc':
            files = files.order_by('created_at', 'pk')
        else:
            files = files.order_by('-created_at', '-pk')

        if self.form.is_valid():
            search = self.form.cleaned_data['search'].lower()
            if search:
                common_files = files.filter(private_level='COMMON')
                return [file for file in common_files if search in file.description.lower()]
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

    def get_queryset(self):
        return accessible_files(self.request.user)


class FileDownloadView(View):
    def get(self, request, pk):
        file = get_object_or_404(accessible_files(request.user), pk=pk)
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

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        if not self.request.user.is_authenticated:
            form.fields.pop('private_level')
        return form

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

    def get_queryset(self):
        return accessible_files(self.request.user)

    def has_permission(self):
        return super().has_permission() or self.get_object().author == self.request.user

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        if self.object.author_id is None:
            form.fields.pop('private_level')
        return form

    def get_success_url(self):
        return reverse('file_app:file_detail', kwargs={'pk': self.object.pk})


class FileDeleteView(PermissionRequiredMixin, DeleteView):
    model = File
    success_url = reverse_lazy('file_app:file_list')
    template_name = 'file_app/delete.html'
    permission_required = 'file_app.delete'

    def get_queryset(self):
        return accessible_files(self.request.user)

    def has_permission(self):
        return super().has_permission() or self.get_object().author == self.request.user
