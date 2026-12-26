
from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.db.models import Q
from django.db.models.functions import Coalesce
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from file_app.forms import FileForm, SearchForm
from file_app.models import File


def accessible_files(user):
    files = File.objects.all()
    if user.has_perm('file_app.view'):
        return files
    condition = Q(private_level='COMMON')
    if user.is_authenticated:
        condition |= Q(author=user)
        condition |= Q(private_level='PRIVATE', private_users__user=user)
    return files.filter(condition).distinct()


def get_shared_file(token):
    return get_object_or_404(File, private_level='LINK_ONLY', share_token=token)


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

    def get_object(self, queryset=None):
        token = self.kwargs.get('token')
        if token is None:
            return super().get_object(queryset)
        return get_shared_file(token)

    def get_queryset(self):
        return accessible_files(self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        file = self.object
        is_author = user == file.author
        token = self.kwargs.get('token')

        if token is None:
            context['download_url'] = reverse('file_app:file_download', kwargs={'pk': file.pk})
        else:
            context['download_url'] = reverse('file_app:file_download_by_link', kwargs={'token': token})

        can_manage_file = token is None or is_author or user.has_perm('file_app.view')
        context['can_edit'] = can_manage_file and (is_author or user.has_perm('file_app.edit'))
        context['can_delete'] = can_manage_file and (is_author or user.has_perm('file_app.delete'))

        can_manage_access = file.private_level == 'PRIVATE' and (
            is_author or user.has_perm('file_app.edit')
        )
        context['can_manage_access'] = can_manage_access
        if can_manage_access:
            context['private_users'] = file.private_users.select_related('user')
        if is_author and file.private_level == 'LINK_ONLY' and file.share_token:
            path = reverse('file_app:file_by_link', kwargs={'token': file.share_token})
            context['share_url'] = self.request.build_absolute_uri(path)
        return context


class FileDownloadView(View):
    def get(self, request, pk=None, token=None):
        if token is None:
            file = get_object_or_404(accessible_files(request.user), pk=pk)
        else:
            file = get_shared_file(token)
        try:
            stream = file.file.open('rb')
        except (ValueError, FileNotFoundError):
            raise Http404('Файл не найден')
        response = FileResponse(stream, as_attachment=True)
        File.objects.filter(pk=file.pk).update(downloads_counter=Coalesce('downloads_counter', 0) + 1)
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





class PrivateAccessAddView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        files = File.objects.filter(private_level='PRIVATE')
        if not request.user.has_perm('file_app.edit'):
            files = files.filter(author=request.user)
        file = get_object_or_404(files, pk=pk)
        username = request.data.get('username', '').strip()
        user = get_user_model().objects.filter(username=username).first()
        if user is None:
            return Response({'detail': 'Пользователь не найден'}, status=404)
        access, created = file.private_users.get_or_create(user=user)
        if not created:
            return Response({'detail': 'Доступ уже выдан'}, status=409)
        return Response({
            'username': user.get_username(),
            'profile_url': reverse('accounts:profile', args=[user.pk]),
            'remove_url': reverse('file_app:access_remove', args=[file.pk, access.pk]),
        }, status=201)


class PrivateAccessRemoveView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk, access_pk):
        files = File.objects.filter(private_level='PRIVATE')
        if not request.user.has_perm('file_app.edit'):
            files = files.filter(author=request.user)
        file = get_object_or_404(files, pk=pk)
        access = get_object_or_404(file.private_users, pk=access_pk)
        access.delete()
        return Response(status=204)
