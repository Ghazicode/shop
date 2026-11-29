from django.views import View
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db import transaction
from accounts.forms import AddressForm
from .models import Order, OrderItem, OrderStatus, DiscountCode
from cart.cart import Cart
from accounts.models import Address
from django.utils import timezone


class OrderDetailView(View):
    def get(self, request, id):
        if not request.user.is_authenticated:
            return redirect("accounts:login")
        form = AddressForm()
        order = get_object_or_404(Order, id=id, user=request.user)
        address = Address.objects.filter(user=request.user)
        return render(
            request,
            "order/order_detail.html",
            {"form": form, "order": order, "address": address},
        )


class CreateOrderView(View):
    def post(self, request):
        if not request.user.is_authenticated:
            return redirect("accounts:login")

        cart = Cart(request)

        if not cart:
            messages.error(request, "سبد خرید شما خالی است.")
            return redirect("cart:detail")

        if address_id := request.POST.get("address"):
            address = get_object_or_404(Address, id=address_id, user=request.user)
        else:
            return redirect("cart:detail")

        try:
            with transaction.atomic():
                total_price = cart.get_final_price()

                order = Order.objects.create(
                    user=request.user, total_price=total_price, address=address
                )

                for item in cart:
                    OrderItem.objects.create(
                        order=order,
                        product=item["product"],
                        product_name=item["product"].title,
                        quantity=item["quantity"],
                        price=item["product"].price,
                        total_price=item["total_price"],
                        discount_percent=item["product"].discount_percent,
                    )

                cart.clear()

            messages.success(request, "فاکتور شما با موفقیت ثبت شد.")
            return redirect("orders:detail", order.id)

        except Exception:
            messages.error(request, "خطایی هنگام ثبت فاکتور رخ داد.")
            return redirect("cart:detail")





class ApplyDiscountView(View):

    def post(self, request, order_id):

        if not request.user.is_authenticated:
            return redirect("accounts:login")

        order = get_object_or_404(
            Order,
            id=order_id,
            user=request.user
        )

        if order.is_paid != OrderStatus.PENDING:
            messages.error(request, "این سفارش قابل تغییر نیست.")
            return redirect("orders:detail", id=order.id)

        if order.discount_code:
            messages.error(request, "قبلاً کد تخفیف برای این سفارش اعمال شده است.")
            return redirect("orders:detail", id=order.id)

        code = request.POST.get("discount_code", "").strip()

        if not code:
            messages.error(request, "لطفاً کد تخفیف را وارد کنید.")
            return redirect("orders:detail", id=order.id)

        discount = DiscountCode.objects.filter(
            code__iexact=code
        ).first()

        if not discount:
            messages.error(request, "کد تخفیف پیدا نشد.")

        elif not discount.is_active:
            messages.error(request, "این کد تخفیف غیرفعال است.")

        elif timezone.now() < discount.start_date:
            messages.error(request, "زمان شروع استفاده از این کد تخفیف نرسیده است.")

        elif timezone.now() > discount.end_date:
            messages.error(request, "مهلت استفاده از این کد تخفیف تمام شده است.")

        elif discount.usage_limit == 0:
            messages.error(request, "ظرفیت استفاده از این کد تخفیف تمام شده است.")

        else:
            discount_amount = (
                order.total_price * discount.discount_percent
            ) // 100

            order.total_price -= discount_amount
            order.discount_code = discount

            order.save(update_fields=["total_price", "discount_code"])

            discount.usage_limit -= 1
            discount.save(update_fields=["usage_limit"])

            messages.success(
                request,
                f"کد تخفیف با موفقیت اعمال شد. {discount.discount_percent}٪ تخفیف"
            )

        return redirect("orders:detail", id=order.id)