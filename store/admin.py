import json
from decimal import Decimal
from django.contrib import admin
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html, mark_safe
from django.urls import path, reverse
from django.http import JsonResponse
from django.db.models import Sum, Count, Q, Max
from django.contrib import messages

from .models import (
    Category,
    IPhoneModel,
    Product,
    ProductGalleryImage,
    Order,
    OrderItem,
    Wishlist,
    ContactInquiry,
)


# ==============================================================================
# 1. CATEGORY & IPHONE MODEL ADMINS
# ==============================================================================

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'products_count', 'created_at')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name', 'description')

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(total_products=Count('products'))

    def products_count(self, obj):
        count = getattr(obj, 'total_products', obj.products.count())
        url = f"{reverse('admin:store_product_changelist')}?category__id__exact={obj.id}"
        return format_html('<a href="{}" class="order-count-badge">🏷️ {} Cases</a>', url, count)
    products_count.short_description = "Products"
    products_count.admin_order_field = 'total_products'


@admin.register(IPhoneModel)
class IPhoneModelAdmin(admin.ModelAdmin):
    list_display = ('name', 'series', 'order_priority', 'products_count')
    list_filter = ('series',)
    search_fields = ('name', 'series')
    ordering = ('-order_priority', 'name')

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(total_products=Count('products'))

    def products_count(self, obj):
        count = getattr(obj, 'total_products', obj.products.count())
        url = f"{reverse('admin:store_product_changelist')}?iphone_model__id__exact={obj.id}"
        return format_html('<a href="{}" class="order-count-badge">📱 {} Cases</a>', url, count)
    products_count.short_description = "Compatible Cases"
    products_count.admin_order_field = 'total_products'


# ==============================================================================
# 2. PRODUCT ADMIN (INTERACTIVE STOCK MANAGEMENT)
# ==============================================================================

class StockStatusFilter(admin.SimpleListFilter):
    title = 'Inventory Level'
    parameter_name = 'stock_level'

    def lookups(self, request, model_admin):
        return [
            ('out', '🔴 Out of Stock (0)'),
            ('low', '🟡 Low Stock (1 - 5)'),
            ('adequate', '🟢 Adequate Stock (6 - 20)'),
            ('surplus', '📦 Surplus Stock (> 20)'),
        ]

    def queryset(self, request, queryset):
        if self.value() == 'out':
            return queryset.filter(Q(stock=0) | Q(is_available=False))
        if self.value() == 'low':
            return queryset.filter(stock__gte=1, stock__lte=5, is_available=True)
        if self.value() == 'adequate':
            return queryset.filter(stock__gte=6, stock__lte=20, is_available=True)
        if self.value() == 'surplus':
            return queryset.filter(stock__gt=20, is_available=True)
        return queryset


class ProductGalleryImageInline(admin.TabularInline):
    model = ProductGalleryImage
    extra = 1
    fields = ('image', 'alt_text', 'position')


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'thumbnail_preview',
        'name',
        'brand_display',
        'category',
        'price_display',
        'stock_control',
        'availability_status',
        'product_actions',
    )
    list_display_links = ('thumbnail_preview', 'name')
    list_filter = (
        StockStatusFilter,
        'category',
        'iphone_model__series',
        'is_featured',
        'is_available',
    )
    search_fields = ('name', 'description', 'iphone_model__name')
    prepopulated_fields = {'slug': ('name',)}
    autocomplete_fields = ('category', 'iphone_model')
    actions = [
        'add_10_stock',
        'add_25_stock',
        'mark_as_out_of_stock',
        'mark_as_in_stock',
        'mark_as_featured',
        'remove_featured',
    ]
    inlines = [ProductGalleryImageInline]

    class Media:
        css = {
            'all': ('store/css/admin_interactive.css',)
        }
        js = ('store/js/admin_stock.js',)

    # --- Custom URLs for AJAX & Live stock updates ---
    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                'live-stock-feed/',
                self.admin_site.admin_view(self.live_stock_feed),
                name='store_product_live_feed',
            ),
            path(
                '<int:product_id>/quick-stock/',
                self.admin_site.admin_view(self.quick_stock_update),
                name='store_product_quick_stock',
            ),
        ]
        return custom_urls + urls

    def quick_stock_update(self, request, product_id):
        if request.method != 'POST':
            return JsonResponse({'success': False, 'error': 'Method not allowed'}, status=405)

        if not self.has_change_permission(request):
            return JsonResponse({'success': False, 'error': 'Permission denied'}, status=403)

        try:
            data = json.loads(request.body.decode('utf-8'))
            delta = data.get('delta')
            exact_stock = data.get('stock')
        except (ValueError, json.JSONDecodeError):
            return JsonResponse({'success': False, 'error': 'Invalid payload'}, status=400)

        try:
            product = Product.objects.get(pk=product_id)
        except Product.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Product not found'}, status=404)

        if exact_stock is not None:
            try:
                new_stock = max(0, int(exact_stock))
            except (ValueError, TypeError):
                return JsonResponse({'success': False, 'error': 'Invalid stock number'}, status=400)
        elif delta is not None:
            try:
                new_stock = max(0, product.stock + int(delta))
            except (ValueError, TypeError):
                return JsonResponse({'success': False, 'error': 'Invalid delta number'}, status=400)
        else:
            return JsonResponse({'success': False, 'error': 'No delta or stock provided'}, status=400)

        product.stock = new_stock

        if product.stock == 0:
            product.is_available = False
            stock_class = 'stock-out'
            stock_icon = '✕'
            stock_text = 'Out of Stock (0)'
        elif product.stock <= 5:
            product.is_available = True
            stock_class = 'stock-low'
            stock_icon = '⚠️'
            stock_text = f'Low Stock ({product.stock})'
        else:
            product.is_available = True
            stock_class = 'stock-ok'
            stock_icon = '✓'
            stock_text = f'In Stock ({product.stock})'

        product.save(update_fields=['stock', 'is_available'])

        total_products = Product.objects.count()
        total_stock = Product.objects.aggregate(total=Sum('stock'))['total'] or 0
        low_stock_count = Product.objects.filter(stock__gte=1, stock__lte=5, is_available=True).count()
        out_of_stock_count = Product.objects.filter(Q(stock=0) | Q(is_available=False)).count()

        return JsonResponse({
            'success': True,
            'product_id': product.id,
            'stock': product.stock,
            'is_available': product.is_available,
            'stock_class': stock_class,
            'stock_icon': stock_icon,
            'stock_text': stock_text,
            'kpis': {
                'total_products': total_products,
                'total_stock': f"{total_stock:,}",
                'low_stock_count': low_stock_count,
                'out_of_stock_count': out_of_stock_count,
            }
        })

    def live_stock_feed(self, request):
        if not self.has_view_permission(request):
            return JsonResponse({'success': False, 'error': 'Permission denied'}, status=403)

        raw_ids = request.GET.get('ids', '')
        product_ids = []
        if raw_ids:
            for item in raw_ids.split(','):
                item = item.strip()
                if item.isdigit():
                    product_ids.append(int(item))

        qs = Product.objects.all()
        if product_ids:
            qs = qs.filter(id__in=product_ids)

        items = []
        for p in qs:
            if p.stock == 0 or not p.is_available:
                s_class, s_icon, s_text = 'stock-out', '✕', f'Out of Stock (0)'
            elif p.stock <= 5:
                s_class, s_icon, s_text = 'stock-low', '⚠️', f'Low Stock ({p.stock})'
            else:
                s_class, s_icon, s_text = 'stock-ok', '✓', f'In Stock ({p.stock})'

            items.append({
                'id': p.id,
                'stock': p.stock,
                'is_available': p.is_available,
                'stock_class': s_class,
                'stock_icon': s_icon,
                'stock_text': s_text,
            })

        total_products = Product.objects.count()
        total_stock = Product.objects.aggregate(total=Sum('stock'))['total'] or 0
        low_stock_count = Product.objects.filter(stock__gte=1, stock__lte=5, is_available=True).count()
        out_of_stock_count = Product.objects.filter(Q(stock=0) | Q(is_available=False)).count()

        return JsonResponse({
            'success': True,
            'products': items,
            'kpis': {
                'total_products': total_products,
                'total_stock': f"{total_stock:,}",
                'low_stock_count': low_stock_count,
                'out_of_stock_count': out_of_stock_count,
            }
        })

    # --- ChangeList KPI metrics ---
    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        total_products = Product.objects.count()
        in_stock_count = Product.objects.filter(stock__gt=5, is_available=True).count()
        low_stock_count = Product.objects.filter(stock__gte=1, stock__lte=5, is_available=True).count()
        out_of_stock_count = Product.objects.filter(Q(stock=0) | Q(is_available=False)).count()

        extra_context['kpi_metrics'] = [
            {
                'icon': '▦',
                'color': 'blue',
                'label': 'Total Products',
                'value': total_products,
                'subtext': 'All products in catalog',
            },
            {
                'icon': '✓',
                'color': 'green',
                'label': 'In Stock',
                'value': in_stock_count,
                'subtext': 'More than 5 units available',
            },
            {
                'icon': '!',
                'color': 'amber',
                'label': 'Low Stock',
                'value': low_stock_count,
                'subtext': '1–5 units remaining',
            },
            {
                'icon': '×',
                'color': 'red',
                'label': 'Out of Stock',
                'value': out_of_stock_count,
                'subtext': 'Products requiring restock',
            },
        ]
        return super().changelist_view(request, extra_context=extra_context)

    # --- Display columns ---
    def thumbnail_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" class="admin-thumb" alt="{}" title="Click to view details" />',
                obj.image.url,
                obj.name,
            )
        return mark_safe('<span class="thumb-placeholder">📱</span>')
    thumbnail_preview.short_description = "Preview"

    def brand_display(self, obj):
        return mark_safe('<span class="product-brand"><span class="brand-dot"></span>Apple</span>')
    brand_display.short_description = "Brand"

    def availability_status(self, obj):
        if obj.stock == 0 or not obj.is_available:
            return mark_safe('<span class="product-status status-out">Out of stock</span>')
        if obj.stock <= 5:
            return mark_safe('<span class="product-status status-low">Low stock</span>')
        return mark_safe('<span class="product-status status-in">In stock</span>')
    availability_status.short_description = "Status"

    def product_actions(self, obj):
        change_url = reverse('admin:store_product_change', args=[obj.pk])
        delete_url = reverse('admin:store_product_delete', args=[obj.pk])
        return format_html(
            '<div class="product-row-actions">'
            '<a class="product-edit-action" href="{}" title="Edit product">Edit</a>'
            '<a class="product-delete-action" href="{}" title="Delete product">Delete</a>'
            '</div>',
            change_url,
            delete_url,
        )
    product_actions.short_description = "Actions"

    def price_display(self, obj):
        if obj.discount_price and obj.discount_price < obj.price:
            return format_html(
                '<div>'
                '<span style="font-weight:700; color:#0f172a;">₹{}</span><br>'
                '<span style="text-decoration:line-through; color:#94a3b8; font-size:11px;">₹{}</span> '
                '<span style="background:#fee2e2; color:#ef4444; font-size:10px; font-weight:700; padding:1px 5px; border-radius:4px;">-{}%</span>'
                '</div>',
                f"{obj.discount_price:,.2f}",
                f"{obj.price:,.2f}",
                obj.discount_percentage,
            )
        return format_html('<span style="font-weight:700; color:#0f172a;">₹{}</span>', f"{obj.price:,.2f}")
    price_display.short_description = "Price"
    price_display.admin_order_field = 'price'

    def stock_control(self, obj):
        if obj.stock == 0 or not obj.is_available:
            pill_class = 'stock-out'
            icon = '✕'
            text = f"Out of Stock ({obj.stock})"
        elif obj.stock <= 5:
            pill_class = 'stock-low'
            icon = '⚠️'
            text = f"Low Stock ({obj.stock})"
        else:
            pill_class = 'stock-ok'
            icon = '✓'
            text = f"In Stock ({obj.stock})"

        return format_html(
            '<div class="live-stock-widget" data-product-id="{}" data-current-stock="{}">'
            '  <div class="live-stock-top">'
            '    <span class="stock-pill {}">'
            '      <span>{}</span> <span>{}</span>'
            '    </span>'
            '    <span class="live-dot" title="Live synced item"></span>'
            '  </div>'
            '  <div class="live-stock-controls">'
            '    <button type="button" class="stock-btn stock-dec" data-delta="-5" title="Remove 5 units">-5</button>'
            '    <button type="button" class="stock-btn stock-dec" data-delta="-1" title="Remove 1 unit">-1</button>'
            '    <div class="live-input-box">'
            '      <input type="number" min="0" class="live-stock-input" value="{}" title="Type number and press Enter or ✓">'
            '      <button type="button" class="live-save-btn" title="Save new stock">✓</button>'
            '    </div>'
            '    <button type="button" class="stock-btn stock-inc" data-delta="1" title="Add 1 unit">+1</button>'
            '    <button type="button" class="stock-btn stock-inc" data-delta="5" title="Add 5 units">+5</button>'
            '    <button type="button" class="stock-btn stock-inc" data-delta="10" title="Add 10 units">+10</button>'
            '  </div>'
            '</div>',
            obj.id,
            obj.stock,
            pill_class,
            icon,
            text,
            obj.stock,
        )
    stock_control.short_description = "Live Stock Controller"
    stock_control.admin_order_field = 'stock'

    # --- Bulk admin actions ---
    @admin.action(description="📦 Add +10 units to selected products")
    def add_10_stock(self, request, queryset):
        for product in queryset:
            product.stock += 10
            product.is_available = True
            product.save(update_fields=['stock', 'is_available'])
        self.message_user(request, f"Successfully added +10 units to {queryset.count()} product(s).", messages.SUCCESS)

    @admin.action(description="🚀 Add +25 units to selected products")
    def add_25_stock(self, request, queryset):
        for product in queryset:
            product.stock += 25
            product.is_available = True
            product.save(update_fields=['stock', 'is_available'])
        self.message_user(request, f"Successfully added +25 units to {queryset.count()} product(s).", messages.SUCCESS)

    @admin.action(description="🔴 Mark selected products as Out of Stock (0)")
    def mark_as_out_of_stock(self, request, queryset):
        queryset.update(stock=0, is_available=False)
        self.message_user(request, f"Marked {queryset.count()} product(s) as Out of Stock.", messages.WARNING)

    @admin.action(description="🟢 Mark selected products as In Stock (15 units)")
    def mark_as_in_stock(self, request, queryset):
        queryset.update(stock=15, is_available=True)
        self.message_user(request, f"Restocked {queryset.count()} product(s) with 15 units.", messages.SUCCESS)

    @admin.action(description="⭐ Mark selected as Featured")
    def mark_as_featured(self, request, queryset):
        queryset.update(is_featured=True)
        self.message_user(request, f"{queryset.count()} product(s) marked as featured.", messages.SUCCESS)

    @admin.action(description="⚪ Remove from Featured")
    def remove_featured(self, request, queryset):
        queryset.update(is_featured=False)
        self.message_user(request, f"{queryset.count()} product(s) removed from featured.", messages.SUCCESS)


# ==============================================================================
# 3. ORDER ADMIN (INTERACTIVE CUSTOMER & FULFILLMENT DETAILS)
# ==============================================================================

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    can_delete = False
    readonly_fields = ('product_preview', 'product_name', 'iphone_model_name', 'price', 'quantity', 'subtotal')
    fields = ('product_preview', 'product_name', 'iphone_model_name', 'price', 'quantity', 'subtotal')

    def product_preview(self, obj):
        if obj.product and obj.product.image:
            return format_html(
                '<img src="{}" class="admin-thumb" alt="{}" />',
                obj.product.image.url,
                obj.product_name,
            )
        return mark_safe('<span class="thumb-placeholder">📱</span>')
    product_preview.short_description = "Image"


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'order_number_badge',
        'customer_details',
        'items_summary',
        'formatted_total',
        'payment_status_badge',
        'order_status_badge',
        'created_at',
    )
    list_display_links = ('order_number_badge',)
    list_filter = (
        'order_status',
        'payment_status',
        'payment_method',
        'created_at',
    )
    search_fields = (
        'order_number',
        'full_name',
        'email',
        'phone',
        'city',
        'state',
        'user__username',
    )
    inlines = [OrderItemInline]
    readonly_fields = (
        'order_number',
        'customer_card',
        'total_amount',
        'created_at',
        'updated_at',
    )
    fieldsets = (
        ("Order Identification", {
            'fields': ('order_number', 'order_status', 'created_at', 'updated_at')
        }),
        ("Customer Information", {
            'fields': ('customer_card', 'user', 'full_name', 'email', 'phone')
        }),
        ("Shipping & Delivery Address", {
            'fields': ('address', 'city', 'state', 'pincode')
        }),
        ("Payment Details", {
            'fields': ('total_amount', 'payment_method', 'payment_status')
        }),
    )
    actions = [
        'mark_confirmed',
        'mark_packed',
        'mark_shipped',
        'mark_delivered',
        'mark_cancelled',
        'mark_paid',
    ]

    class Media:
        css = {
            'all': ('store/css/admin_interactive.css',)
        }
    # --- ChangeList KPI metrics ---
    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        total_orders = Order.objects.count()
        total_sales = Order.objects.aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')
        pending_orders = Order.objects.filter(order_status__in=['PENDING', 'CONFIRMED', 'PACKED']).count()
        delivered_orders = Order.objects.filter(order_status='DELIVERED').count()

        extra_context['kpi_metrics'] = [
            {
                'icon': '🛍️',
                'color': 'blue',
                'label': 'Total Orders',
                'value': total_orders,
                'subtext': 'Lifetime customer orders',
            },
            {
                'icon': '💰',
                'color': 'green',
                'label': 'Total Revenue',
                'value': f"₹{total_sales:,.2f}",
                'subtext': 'Gross order merchandise value',
            },
            {
                'icon': '⏳',
                'color': 'amber',
                'label': 'Pending Processing',
                'value': pending_orders,
                'subtext': 'Confirmed / Packed needing shipping',
            },
            {
                'icon': '🚚',
                'color': 'purple',
                'label': 'Delivered Orders',
                'value': delivered_orders,
                'subtext': 'Successfully completed shipments',
            },
        ]
        return super().changelist_view(request, extra_context=extra_context)

    # --- Display columns ---
    def order_number_badge(self, obj):
        return format_html(
            '<div style="font-weight:800; font-family:monospace; color:#0071e3; font-size:13px;">#{}</div>'
            '<span style="font-size:10px; color:#64748b;">{}</span>',
            obj.order_number,
            obj.payment_method,
        )
    order_number_badge.short_description = "Order #"
    order_number_badge.admin_order_field = 'order_number'

    def customer_details(self, obj):
        user_url = reverse('admin:auth_user_change', args=[obj.user.id])
        return format_html(
            '<div class="customer-cell">'
            '  <span class="customer-name">'
            '    <a href="{}" style="font-weight:700; color:#0f172a; text-decoration:none;">{}</a>'
            '    <span style="color:#64748b; font-size:11px; font-weight:normal;">(@{})</span>'
            '  </span>'
            '  <div class="customer-meta">'
            '    <a href="tel:{}" class="contact-pill tel" title="Click to call">📞 {}</a>'
            '    <a href="mailto:{}" class="contact-pill email" title="Click to email">✉️ {}</a>'
            '  </div>'
            '  <span style="font-size:11px; color:#64748b;">📍 {}, {}</span>'
            '</div>',
            user_url,
            obj.full_name,
            obj.user.username,
            obj.phone,
            obj.phone,
            obj.email,
            obj.email,
            obj.city,
            obj.state,
        )
    customer_details.short_description = "Customer Details"

    def customer_card(self, obj):
        user_url = reverse('admin:auth_user_change', args=[obj.user.id])
        return format_html(
            '<div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:10px; padding:12px 16px; max-width:550px;">'
            '  <div style="font-size:14px; font-weight:700; margin-bottom:6px;">👤 {} <span style="font-size:12px; font-weight:normal; color:#64748b;">(<a href="{}" style="color:#0071e3;">View Account @{}</a>)</span></div>'
            '  <div style="display:flex; gap:12px; margin-bottom:8px;">'
            '    <a href="tel:{}" class="contact-pill tel">📞 {}</a>'
            '    <a href="mailto:{}" class="contact-pill email">✉️ {}</a>'
            '  </div>'
            '  <div style="font-size:12px; color:#475569; line-height:1.4;">'
            '    <strong>Delivery Address:</strong><br>{}, {}, {} - {}'
            '  </div>'
            '</div>',
            obj.full_name,
            user_url,
            obj.user.username,
            obj.phone,
            obj.phone,
            obj.email,
            obj.email,
            obj.address,
            obj.city,
            obj.state,
            obj.pincode,
        )
    customer_card.short_description = "Customer Summary"

    def items_summary(self, obj):
        items = obj.items.all()[:3]
        total_items = obj.items.count()
        lines = []
        for it in items:
            lines.append(f"{it.quantity}x {it.product_name}")
        text = ", ".join(lines)
        if total_items > 3:
            text += f" +{total_items - 3} more"
        return format_html('<span style="font-size:12px; color:#334155;">{}</span>', text)
    items_summary.short_description = "Items"

    def formatted_total(self, obj):
        if obj.total_amount is None:
            return "-"
        return format_html('<span style="font-weight:800; font-size:13px; color:#0f172a;">₹{}</span>', f"{obj.total_amount:,.2f}")
    formatted_total.short_description = "Total Amount"
    formatted_total.admin_order_field = 'total_amount'

    def payment_status_badge(self, obj):
        status_map = {
            'PAID': ('status-paid', '✓ Paid'),
            'PENDING': ('status-shipped', '⏳ Pending'),
            'COD': ('status-cod', '💵 COD'),
        }
        css_class, label = status_map.get(obj.payment_status, ('status-pending', obj.payment_status))
        return format_html('<span class="status-pill {}">{}</span>', css_class, label)
    payment_status_badge.short_description = "Payment"
    payment_status_badge.admin_order_field = 'payment_status'

    def order_status_badge(self, obj):
        status_map = {
            'CONFIRMED': ('status-confirmed', 'Confirmed'),
            'PACKED': ('status-packed', 'Packed'),
            'SHIPPED': ('status-shipped', 'Shipped'),
            'DELIVERED': ('status-delivered', 'Delivered'),
            'CANCELLED': ('status-cancelled', 'Cancelled'),
            'PENDING': ('status-pending', 'Pending'),
        }
        css_class, label = status_map.get(obj.order_status, ('status-pending', obj.order_status))
        return format_html('<span class="status-pill {}">{}</span>', css_class, label)
    order_status_badge.short_description = "Order Status"
    order_status_badge.admin_order_field = 'order_status'

    # --- Fulfillment actions ---
    @admin.action(description="📦 Mark selected orders as CONFIRMED")
    def mark_confirmed(self, request, queryset):
        queryset.update(order_status='CONFIRMED')
        self.message_user(request, f"{queryset.count()} order(s) updated to Confirmed.", messages.SUCCESS)

    @admin.action(description="🎁 Mark selected orders as PACKED")
    def mark_packed(self, request, queryset):
        queryset.update(order_status='PACKED')
        self.message_user(request, f"{queryset.count()} order(s) updated to Packed.", messages.SUCCESS)

    @admin.action(description="🚚 Mark selected orders as SHIPPED")
    def mark_shipped(self, request, queryset):
        queryset.update(order_status='SHIPPED')
        self.message_user(request, f"{queryset.count()} order(s) updated to Shipped.", messages.SUCCESS)

    @admin.action(description="✅ Mark selected orders as DELIVERED")
    def mark_delivered(self, request, queryset):
        queryset.update(order_status='DELIVERED')
        self.message_user(request, f"{queryset.count()} order(s) updated to Delivered.", messages.SUCCESS)

    @admin.action(description="🛑 Mark selected orders as CANCELLED")
    def mark_cancelled(self, request, queryset):
        queryset.update(order_status='CANCELLED')
        self.message_user(request, f"{queryset.count()} order(s) cancelled.", messages.WARNING)

    @admin.action(description="💳 Mark payment as PAID")
    def mark_paid(self, request, queryset):
        queryset.update(payment_status='PAID')
        self.message_user(request, f"{queryset.count()} order(s) payment updated to Paid.", messages.SUCCESS)


@admin.register(ContactInquiry)
class ContactInquiryAdmin(admin.ModelAdmin):
    list_display = ('subject', 'name', 'email', 'is_resolved', 'created_at')
    list_filter = ('is_resolved', 'created_at')
    search_fields = ('name', 'email', 'subject', 'message')
    readonly_fields = ('created_at',)
    fields = ('name', 'email', 'subject', 'message', 'is_resolved', 'created_at')


# ==============================================================================
# 4. CUSTOMER DETAILS & USER ADMIN ENHANCEMENTS
# ==============================================================================

class CustomerOrderInline(admin.TabularInline):
    model = Order
    extra = 0
    can_delete = False
    readonly_fields = ('order_link', 'created_at', 'total_amount_formatted', 'payment_status', 'order_status')
    fields = ('order_link', 'created_at', 'total_amount_formatted', 'payment_status', 'order_status')

    def order_link(self, obj):
        if not obj.pk:
            return "-"
        url = reverse('admin:store_order_change', args=[obj.pk])
        return format_html('<a href="{}" style="font-weight:700; color:#0071e3;">#{}</a>', url, obj.order_number)
    order_link.short_description = "Order Number"

    def total_amount_formatted(self, obj):
        if obj.total_amount is None:
            return "-"
        return format_html('<strong>₹{}</strong>', f"{obj.total_amount:,.2f}")
    total_amount_formatted.short_description = "Total Amount"


class CustomerWishlistInline(admin.TabularInline):
    model = Wishlist
    extra = 0
    readonly_fields = ('product_preview', 'product_link', 'created_at')
    fields = ('product_preview', 'product_link', 'created_at')

    def product_preview(self, obj):
        if obj.product and obj.product.image:
            return format_html('<img src="{}" class="admin-thumb" alt="{}" />', obj.product.image.url, obj.product.name)
        return "-"
    product_preview.short_description = "Thumbnail"

    def product_link(self, obj):
        if obj.product:
            url = reverse('admin:store_product_change', args=[obj.product.pk])
            return format_html('<a href="{}" style="font-weight:600; color:#0071e3;">{}</a>', url, obj.product.name)
        return "-"
    product_link.short_description = "Saved Case"


class CustomerActivityFilter(admin.SimpleListFilter):
    title = 'Customer Purchase Activity'
    parameter_name = 'activity'

    def lookups(self, request, model_admin):
        return [
            ('with_orders', '🛍️ Active Buyers (≥ 1 Order)'),
            ('no_orders', '👤 Registered Browsers (0 Orders)'),
            ('high_value', '💎 VIP Customers (Spent > ₹2,000)'),
        ]

    def queryset(self, request, queryset):
        if self.value() == 'with_orders':
            return queryset.filter(orders__isnull=False).distinct()
        if self.value() == 'no_orders':
            return queryset.filter(orders__isnull=True)
        if self.value() == 'high_value':
            return queryset.filter(orders__total_amount__gt=2000).distinct()
        return queryset


admin.site.unregister(User)


@admin.register(User)
class CustomerAdmin(UserAdmin):
    list_display = (
        'username',
        'customer_name',
        'customer_contact',
        'orders_badge',
        'lifetime_spent',
        'last_order_info',
        'is_staff',
        'date_joined',
    )
    list_filter = (CustomerActivityFilter, 'is_staff', 'is_active', 'date_joined')
    search_fields = ('username', 'first_name', 'last_name', 'email', 'orders__phone')
    inlines = [CustomerOrderInline, CustomerWishlistInline]

    class Media:
        css = {
            'all': ('store/css/admin_interactive.css',)
        }

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(
            orders_count=Count('orders', distinct=True),
            total_spent_val=Sum('orders__total_amount'),
            last_order_date=Max('orders__created_at'),
        )

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        total_customers = User.objects.count()
        customers_with_orders = User.objects.filter(orders__isnull=False).distinct().count()
        total_revenue = Order.objects.aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')

        extra_context['kpi_metrics'] = [
            {
                'icon': '👥',
                'color': 'blue',
                'label': 'Total Customers',
                'value': total_customers,
                'subtext': 'Registered customer profiles',
            },
            {
                'icon': '🛍️',
                'color': 'green',
                'label': 'Active Buyers',
                'value': customers_with_orders,
                'subtext': f"{int((customers_with_orders / max(1, total_customers)) * 100)}% purchase conversion rate",
            },
            {
                'icon': '💎',
                'color': 'purple',
                'label': 'Total Customer Value',
                'value': f"₹{total_revenue:,.2f}",
                'subtext': 'Cumulative lifetime gross revenue',
            },
        ]
        return super().changelist_view(request, extra_context=extra_context)

    def customer_name(self, obj):
        full = obj.get_full_name()
        if full:
            return format_html('<span style="font-weight:700; color:#0f172a;">{}</span>', full)
        return mark_safe('<span style="color:#94a3b8; font-style:italic;">No name set</span>')
    customer_name.short_description = "Full Name"
    customer_name.admin_order_field = 'first_name'

    def customer_contact(self, obj):
        latest_order = obj.orders.order_by('-created_at').first()
        phone = latest_order.phone if latest_order else None

        elements = []
        if obj.email:
            elements.append(f'<a href="mailto:{obj.email}" class="contact-pill email" title="Send Email">✉️ {obj.email}</a>')
        if phone:
            elements.append(f'<a href="tel:{phone}" class="contact-pill tel" title="Call Customer">📞 {phone}</a>')

        if not elements:
            return mark_safe('<span style="color:#94a3b8;">No contact details</span>')

        return format_html('<div class="customer-meta">{}</div>', mark_safe(' '.join(elements)))
    customer_contact.short_description = "Contact Info"

    def orders_badge(self, obj):
        count = getattr(obj, 'orders_count', obj.orders.count())
        if count == 0:
            return mark_safe('<span style="color:#94a3b8; font-size:12px;">0 Orders</span>')

        url = f"{reverse('admin:store_order_changelist')}?user__id__exact={obj.id}"
        return format_html(
            '<a href="{}" class="order-count-badge" title="Click to view customer orders">'
            '  <span>🛍️</span> <span>{} Order{}</span>'
            '</a>',
            url,
            count,
            's' if count != 1 else '',
        )
    orders_badge.short_description = "Orders"
    orders_badge.admin_order_field = 'orders_count'

    def lifetime_spent(self, obj):
        total = getattr(obj, 'total_spent_val', None)
        if total is None:
            total = obj.orders.aggregate(t=Sum('total_amount'))['t'] or Decimal('0.00')
        if total > 0:
            return format_html('<span class="ltv-badge">₹{}</span>', f"{total:,.2f}")
        return mark_safe('<span style="color:#94a3b8; font-size:12px;">₹0.00</span>')
    lifetime_spent.short_description = "Lifetime Spend"
    lifetime_spent.admin_order_field = 'total_spent_val'

    def last_order_info(self, obj):
        last_date = getattr(obj, 'last_order_date', None)
        if not last_date:
            latest = obj.orders.order_by('-created_at').first()
            last_date = latest.created_at if latest else None

        if last_date:
            return format_html('<span style="font-size:11px; color:#475569;">{}</span>', last_date.strftime('%d %b %Y, %I:%M %p'))
        return mark_safe('<span style="color:#94a3b8; font-size:11px;">Never</span>')
    last_order_info.short_description = "Last Order"
    last_order_info.admin_order_field = 'last_order_date'


# ==============================================================================
# 5. WISHLIST ADMIN
# ==============================================================================

@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):
    list_display = ('user_link', 'product_link', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('user__username', 'product__name')

    def user_link(self, obj):
        url = reverse('admin:auth_user_change', args=[obj.user.id])
        return format_html('<a href="{}" style="font-weight:700; color:#0071e3;">@{}</a>', url, obj.user.username)
    user_link.short_description = "Customer"

    def product_link(self, obj):
        url = reverse('admin:store_product_change', args=[obj.product.id])
        return format_html('<a href="{}" style="color:#0f172a;">{}</a>', url, obj.product.name)
    product_link.short_description = "Saved Product"
