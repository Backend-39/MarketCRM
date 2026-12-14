from django.shortcuts import render, redirect
from django.views import View
from django.contrib.auth import login, logout, authenticate
from django.views.decorators.cache import never_cache
from django.utils.decorators import method_decorator
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages


@method_decorator(never_cache, name='dispatch')
class LoginView(View):
    def get(self, request):
        if request.user.is_authenticated:
            logout(request)
        return render(request, 'login.html')
    def post(self, request):
        data = request.POST
        user = authenticate(
            request,
            username = data.get('username'),
            password = data.get('password')
        )
        if user is not None:
            login(request, user)
            messages.success(
                request,
                "Tizimga muvafaqqiyatli kirdingiz!"
            )
            if user.is_superuser:
                return redirect('/admin/')
            else:
                return redirect('sections')
        else:
            messages.error(
                request,
                message="Foydalanuvchi nomi yoki parol xato!"
            )
            return self.get(request)    

class LogoutView(LoginRequiredMixin,View):
    def get(self, request):
        logout(request)
        return redirect('user-login')

class ProfileView(LoginRequiredMixin, View):
    def get(self, request):
        return render(request, 'profile.html')