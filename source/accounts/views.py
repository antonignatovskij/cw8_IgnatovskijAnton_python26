from django.contrib.auth import get_user_model, login
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.paginator import Paginator
from django.shortcuts import redirect
from django.urls import reverse
from django.views.generic import CreateView, DetailView, UpdateView

from accounts.forms import MyUserCreationForm, UserUpdateForm


class RegisterView(CreateView):
    form_class = MyUserCreationForm
    model = get_user_model()
    template_name = 'accounts/register.html'

    def form_valid(self, form):
        self.object = form.save()
        login(self.request, self.object)
        return redirect(self.get_success_url())

    def get_success_url(self):
        return reverse('accounts:profile', kwargs={'pk': self.object.pk})


class UserDetailView(DetailView):
    model = get_user_model()
    template_name = 'accounts/profile.html'
    context_object_name = 'user'
    paginate_related_by = 10

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        files = self.object.files.order_by('-created_at', '-pk')
        if self.request.user != self.object:
            files = files.filter(private_level='COMMON')
        paginator = Paginator(files, self.paginate_related_by)
        page_number = self.request.GET.get('page', 1)
        page = paginator.get_page(page_number)
        context['paginator'] = paginator
        context['page_obj'] = page
        context['files'] = page.object_list
        context['is_paginated'] = page.has_other_pages()
        return context


class UserUpdateView(UserPassesTestMixin, UpdateView):
    form_class = UserUpdateForm
    template_name = 'accounts/update.html'
    model = get_user_model()

    def test_func(self):
        return self.request.user == self.get_object()

    def get_success_url(self):
        return reverse('accounts:profile', kwargs={'pk': self.object.pk})
