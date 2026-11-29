from django import forms
from django.core.validators import MinLengthValidator, MaxLengthValidator
from django.core.exceptions import ValidationError
import re
from django.contrib.auth import get_user_model

User = get_user_model()
from . import models


class LoginForm(forms.Form):
    email = forms.EmailField(
        max_length=250,
        label="ایمیل",
        widget=forms.EmailInput(
            attrs={
                "class": "form-control",
                "id": "login-id",
                "placeholder": "ایمیل خود را وارد نمایید",
            }
        ),
        validators=[MinLengthValidator(10)],
    )

    password = forms.CharField(
        max_length=250,
        label="رمز عبور",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "id": "login-pass",
                "placeholder": "رمز عبور خود را وارد نمایید",
            }
        ),
        validators=[MinLengthValidator(8)],
    )


class RegisterForm(forms.Form):
    fullname = forms.CharField(
        max_length=250,
        label="نام و نام خانوادگی",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "id": "rag-name",
                "placeholder": "نام و نام خانوادگی خود را وارد نمایید",
            }
        ),
        validators=[MinLengthValidator(5)],
    )
    email = forms.EmailField(
        max_length=250,
        label="ایمیل",
        widget=forms.EmailInput(
            attrs={
                "class": "form-control",
                "id": "reg-email",
                "placeholder": "ایمیل خود را وارد نمایید",
            }
        ),
        validators=[MinLengthValidator(10)],
    )  # 10 == @gmail.com

    phone_number = forms.CharField(
        max_length=11,
        label="شماره تلفن",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "id": "rag-mobile",
                "inputmode": "numeric",
                "placeholder": "شماره تلفن خود را وارد نمایید",
            }
        ),
        validators=[MinLengthValidator(11), MaxLengthValidator(11)],
    )

    password1 = forms.CharField(
        max_length=250,
        label="رمز عبور",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "id": "reg-pass",
                "placeholder": "رمز عبور خود را وارد نمایید",
            }
        ),
        validators=[MinLengthValidator(8)],
    )

    password2 = forms.CharField(
        max_length=250,
        label="تکرار رمز عبور",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "id": "reg-pass",
                "placeholder": "تکرار رمز عبور خود را وارد نمایید",
            }
        ),
        validators=[MinLengthValidator(8)],
    )

    def clean(self):
        cleaned_data = super().clean()

        password1 = cleaned_data.get("password1")
        password2 = cleaned_data.get("password2")

        if password1 and password2 and password1 != password2:
            self.add_error("password1", "رمزها با یکدیگر مطابقت ندارند")

        return cleaned_data

    def clean_phone_number(self):
        phone_number = self.cleaned_data["phone_number"]

        regex = r"^(?:\+98|0)?9\d{9}$"

        if not re.match(regex, phone_number):
            raise ValidationError("شماره موبایل نامعتبر می‌باشد")

        return phone_number


class ContactForm(forms.ModelForm):
    class Meta:
        model = models.Contact
        exclude = ("status", "created_at", "updated_at")
        widgets = {
            "fullname": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "id": "ct-fullname",
                    "placeholder": "نام و نام خانوادگی خود را وارد نمایید",
                }
            ),
            "email": forms.EmailInput(
                attrs={
                    "class": "form-control",
                    "id": "ct-email",
                    "placeholder": "ایمیل خود را وارد نمایید",
                }
            ),
            "subject": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "id": "ct-subject",
                    "placeholder": "موضوع پیام خود را وارد نمایید",
                }
            ),
            "message": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "id": "ct-text",
                    "placeholder": "پیام خود را بنویسید",
                    "rows": 5,
                }
            ),
        }


class AddressForm(forms.ModelForm):
    class Meta:
        model = models.Address
        exclude = ("is_default", "user", "created_at", "updated_at")
        widgets = {
            "title": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "id": "addr-title",
                    "placeholder": "مثلا خانه",
                }
            ),
            "fullname": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "id": "addr-name",
                    "placeholder": "نام گیرنده سفارش",
                }
            ),
            "phone_number": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "id": "addr-phone",
                    "placeholder": "شماره تلفن گیرنده",
                }
            ),
            "postal_code": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "id": "addr-zip",
                    "placeholder": "کد پستی را وارد نمایید",
                    "min": 10,
                    "max": 10,
                }
            ),
            "full_address": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "id": "addr-text",
                    "placeholder": "استان، شهر، خیابان، کوچه، پلاک و واحد",
                    "rows": 3,
                }
            ),
        }

    def clean_phone_number(self):
        phone_number = self.cleaned_data["phone_number"]

        regex = r"^(?:\+98|0)?9\d{9}$"

        if not re.match(regex, phone_number):
            raise ValidationError("شماره موبایل نامعتبر می‌باشد")

        return phone_number

    def clean_postal_code(self):
        postal_code = self.cleaned_data["postal_code"]

        if not re.match(r"^\d{10}$", postal_code):
            raise ValidationError("کد پستی باید دقیقاً ۱۰ رقم باشد.")

        return postal_code


class UserProfileForm(forms.ModelForm):
    image = forms.ImageField(required=True, label="تصویر مقاله")

    class Meta:
        model = models.Profile
        fields = ["fullname", "phone_number", "image"]

        widgets = {
            "fullname": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "نام و نام خانوادگی",
                }
            ),
            "phone_number": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "شماره موبایل",
                    "inputmode": "numeric",
                }
            ),
        }


from django import forms
from django.contrib.auth.forms import PasswordChangeForm


class PasswordChangeForm(PasswordChangeForm):

    old_password = forms.CharField(
        label="رمز عبور فعلی",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "id": "cur-pass",
                "name": "cur-pass",
                "placeholder": "رمز عیور فعلی خود را وارد نمایید",
                "autocomplete": "current-password",
            }
        ),
    )

    new_password1 = forms.CharField(
        label="رمز عبور جدید",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "id": "new-pass",
                "name": "new-pass",
                "placeholder": "رمز عبور جدید خود را وارد نمایید",
                "autocomplete": "new-password",
            }
        ),
    )

    new_password2 = forms.CharField(
        label="تکرار رمز عبور جدید",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "id": "new-pass2",
                "name": "new-pass2",
                "placeholder": "تکرار رمز عبور جدید خود را وارد نمایید",
                "autocomplete": "new-password",
            }
        ),
    )
