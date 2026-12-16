from django import forms
from django.contrib.auth import get_user_model
from django.db import models
from .models import WishMap, WishCard

User = get_user_model()


class RegisterForm(forms.Form):
    email = forms.EmailField(label="Email")
    password1 = forms.CharField(
        label = "Пароль",
        min_length = 8,
        widget = forms.PasswordInput,
        error_messages = {"min_length": "Пароль должен быть не короче 8 символов."},
    )
    password2 = forms.CharField(
        label = "Повторите пароль",
        widget = forms.PasswordInput,
    )
    agree_pd = forms.BooleanField(
        label = "Согласен на обработку персональных данных",
        required = True,
        error_messages = {"required": "Необходимо согласие на обработку персональных данных."},
    )

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(username=email).exists():
            raise forms.ValidationError("Аккаунт с такой почтой уже зарегистрирован.")
        return email

    def clean(self):
        cleaned_data = super().clean()
        p1 = cleaned_data.get("password1")
        p2 = cleaned_data.get("password2")
        if p1 and p2 and p1 != p2:
            self.add_error("password2", "Пароли не совпадают.")
        return cleaned_data


class LoginForm(forms.Form):
    email = forms.EmailField(label="Email")
    password = forms.CharField(label="Пароль", widget=forms.PasswordInput)





class WishMapForm(forms.ModelForm):
    class TemplateChoices(models.TextChoices):
        EMPTY = "empty", "Пустая карта"
        STARTER = "starter", "Базовый шаблон (3 стартовые цели)"

    template = forms.ChoiceField(
        label="Шаблон",
        choices=TemplateChoices.choices,
        initial=TemplateChoices.EMPTY,
    )

    class Meta:
        model = WishMap
        fields = ["title", "background_type", "background_value", "background_image"]


class WishCardForm(forms.ModelForm):
    class Meta:
        model = WishCard
        fields = ["element_type", "title", "description", "category", "image"]

    def clean_image(self):
        image = self.cleaned_data.get("image")
        if image:
            if image.size > 10 * 1024 * 1024:
                raise forms.ValidationError("Размер файла должен быть не больше 10 МБ.")
            if image.content_type not in ("image/jpeg", "image/png", "image/webp"):
                raise forms.ValidationError("Разрешены только JPG, PNG и WebP.")
        return image