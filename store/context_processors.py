from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db.models import Count, Sum
from django.db.models.functions import TruncDate
from django.urls import reverse
from django.utils import timezone


def cart_and_categories(request):
    """
    Context processor to make cart item count, categories, 
    and wishlist count globally available to all templates.
    """
    cart = request.session.get('cart', {})
    cart_count = 0
    for item in cart.values():
        if isinstance(item, dict):
            cart_count += item.get('quantity', 0)
        elif isinstance(item, int):
            cart_count += item

    # Import inside function to avoid circular imports during startup
    categories = []
    iphone_models = []
    wishlist_count = 0

    try:
        from .models import Category, IPhoneModel, Wishlist
        categories = Category.objects.all()[:8]
        iphone_models = IPhoneModel.objects.all()
        if request.user.is_authenticated:
            wishlist_count = Wishlist.objects.filter(user=request.user).count()
    except Exception:
        # Before migrations are applied
        pass

    return {
        'cart_item_count': cart_count,
        'global_categories': categories,
        'global_iphone_models': iphone_models,
        'global_wishlist_count': wishlist_count,
    }


def admin_dashboard(request):
    if not request.user.is_authenticated or not request.user.is_staff:
        return {}

    is_admin_request = getattr(request.resolver_match, 'namespace', '') == 'admin'
    if not is_admin_request:
        return {}

    context = {
        'admin_profile_url': (
            reverse('admin:auth_user_change', args=[request.user.pk])
            if request.user.has_perm('auth.change_user')
            else reverse('admin:password_change')
        ),
    }

    if request.user.has_perm('store.view_contactinquiry'):
        from .models import ContactInquiry

        context.update({
            'admin_unresolved_inquiries_count': ContactInquiry.objects.filter(
                is_resolved=False
            ).count(),
            'admin_inquiries_url': reverse('admin:store_contactinquiry_changelist'),
        })

    if getattr(request.resolver_match, 'view_name', '') != 'admin:index':
        return context

    if request.user.has_perm('store.view_product'):
        from .models import Product

        products = Product.objects.all()
        low_stock = products.filter(
            stock__gt=0,
            stock__lte=5,
            is_available=True,
        )
        context.update({
            'dashboard_total_products': products.count(),
            'dashboard_low_stock_count': low_stock.count(),
            'dashboard_low_stock_items': low_stock.select_related(
                'iphone_model',
                'category',
            )[:5],
            'dashboard_products_url': reverse('admin:store_product_changelist'),
            'dashboard_inventory_url': (
                f"{reverse('admin:store_product_changelist')}?stock_level=low"
            ),
        })

    if request.user.has_perm('auth.view_user'):
        User = get_user_model()
        context.update({
            'dashboard_total_customers': User.objects.filter(is_staff=False).count(),
            'dashboard_customers_url': reverse('admin:auth_user_changelist'),
        })

    if request.user.has_perm('store.view_order'):
        from .models import Order, OrderItem

        orders = Order.objects.all()
        completed_statuses = ('CONFIRMED', 'PACKED', 'SHIPPED', 'DELIVERED')
        status_counts = dict(
            orders.values_list('order_status').annotate(total=Count('id'))
        )
        context.update({
            'dashboard_total_orders': orders.count(),
            'dashboard_pending_orders': orders.filter(
                order_status__in=('PENDING', 'CONFIRMED', 'PACKED')
            ).count(),
            'dashboard_paid_revenue': (
                orders.filter(payment_status='PAID')
                .exclude(order_status='CANCELLED')
                .aggregate(total=Sum('total_amount'))['total']
                or Decimal('0.00')
            ),
            'dashboard_recent_orders': orders.select_related('user')[:6],
            'dashboard_order_statuses': [
                {
                    'value': value,
                    'label': label,
                    'count': status_counts.get(value, 0),
                }
                for value, label in Order.ORDER_STATUS_CHOICES
            ],
            'dashboard_orders_url': reverse('admin:store_order_changelist'),
        })

        local_today = timezone.localdate()
        chart_start = local_today - timedelta(days=6)
        chart_end = local_today + timedelta(days=1)
        daily_sales = {
            row['day']: row
            for row in orders.filter(
                created_at__date__gte=chart_start,
                created_at__date__lt=chart_end,
            ).exclude(
                order_status='CANCELLED',
            ).annotate(
                day=TruncDate('created_at', tzinfo=timezone.get_current_timezone()),
            ).values(
                'day',
            ).annotate(
                total=Sum('total_amount'),
                order_count=Count('id'),
            )
        }
        chart_values = [
            daily_sales.get(day, {}).get('total') or Decimal('0.00')
            for day in (
                chart_start + timedelta(days=offset)
                for offset in range(7)
            )
        ]
        chart_max = max(chart_values, default=Decimal('0.00'))
        context['dashboard_sales_days'] = [
            {
                'label': (chart_start + timedelta(days=offset)).strftime('%a'),
                'date': (chart_start + timedelta(days=offset)).strftime('%d %b'),
                'total': chart_values[offset],
                'order_count': (
                    daily_sales.get(chart_start + timedelta(days=offset), {})
                    .get('order_count', 0)
                ),
                'height': (
                    int(chart_values[offset] * 100 / chart_max)
                    if chart_max
                    else 0
                ),
            }
            for offset in range(7)
        ]

        if request.user.has_perm('store.view_product'):
            context['dashboard_top_products'] = list(
                OrderItem.objects.filter(
                    product__isnull=False,
                    order__order_status__in=completed_statuses,
                ).values(
                    'product_id',
                    'product__name',
                    'product__iphone_model__name',
                ).annotate(
                    units_sold=Sum('quantity'),
                    sales_value=Sum('subtotal'),
                ).order_by(
                    '-units_sold',
                    'product__name',
                )[:5]
            )

    return context
