import uuid
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, F, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .cart import Cart
from .forms import UserRegisterForm, UserLoginForm, CheckoutForm, ContactForm
from .models import (
    Category,
    ContactInquiry,
    IPhoneModel,
    Order,
    OrderItem,
    Product,
    Wishlist,
)


class CheckoutInventoryError(Exception):
    pass


def home(request):
    """
    Home page view displaying:
    - Hero banner
    - Shop by iPhone Model grid
    - Shop by Category cards
    - Featured Cases grid
    - Why Choose Us section
    - Promotional Banner
    """
    available_products = Product.objects.filter(
        is_available=True,
    ).select_related(
        'category',
        'iphone_model',
    ).order_by(
        'iphone_model__series',
        '-is_featured',
        '-created_at',
    )
    featured_by_series = {}
    product_counts_by_series = {}
    for product in available_products:
        featured_by_series.setdefault(product.iphone_model.series, product)
        product_counts_by_series[product.iphone_model.series] = (
            product_counts_by_series.get(product.iphone_model.series, 0) + 1
        )

    iphone_series_cards = [
        {
            'series': series,
            'product': product,
            'product_count': product_counts_by_series[series],
        }
        for series, product in featured_by_series.items()
    ]
    featured_products = list(featured_by_series.values())
    featured_products.extend(
        product
        for product in Product.objects.filter(
            is_featured=True,
            is_available=True,
        ).select_related('category', 'iphone_model').order_by('-created_at')
        if product not in featured_products
    )
    featured_products = featured_products[:8]
    categories = Category.objects.annotate(num_products=Count('products')).all()
    context = {
        'featured_products': featured_products,
        'categories': categories,
        'iphone_series_cards': iphone_series_cards,
        'product_count': Product.objects.filter(is_available=True).count(),
        'model_count': IPhoneModel.objects.count(),
        'category_count': categories.count(),
    }
    return render(request, 'store/home.html', context)


def products_list(request):
    """
    Product listing page with multi-criteria filtering:
    - Search keyword (q)
    - Category filter (category)
    - iPhone Model filter (model)
    - Price range filter (min_price, max_price)
    - Sorting (price_asc, price_desc, rating, newest)
    """
    products = Product.objects.filter(is_available=True)
    categories = Category.objects.all()
    iphone_models = IPhoneModel.objects.all()

    # Category filter
    selected_category_slug = request.GET.get('category')
    selected_category = None
    if selected_category_slug:
        selected_category = get_object_or_404(Category, slug=selected_category_slug)
        products = products.filter(category=selected_category)

    # iPhone Model filter
    selected_model_id = request.GET.get('model')
    selected_model = None
    selected_series = request.GET.get('series', '').strip()
    if selected_series:
        products = products.filter(iphone_model__series=selected_series)
    if selected_model_id:
        try:
            selected_model = IPhoneModel.objects.get(id=selected_model_id)
            products = products.filter(iphone_model=selected_model)
        except IPhoneModel.DoesNotExist:
            pass

    # Price range filter
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    if min_price:
        try:
            products = products.filter(price__gte=Decimal(min_price))
        except Exception:
            pass
    if max_price:
        try:
            products = products.filter(price__lte=Decimal(max_price))
        except Exception:
            pass

    # Sorting
    sort = request.GET.get('sort', 'newest')
    if sort == 'price_low':
        products = products.order_by('discount_price', 'price')
    elif sort == 'price_high':
        products = products.order_by('-discount_price', '-price')
    elif sort == 'rating':
        products = products.order_by('-rating')
    else:
        # Default newest
        products = products.order_by('-created_at')

    context = {
        'products': products,
        'categories': categories,
        'iphone_models': iphone_models,
        'selected_category': selected_category,
        'selected_model': selected_model,
        'selected_series': selected_series,
        'selected_sort': sort,
        'min_price': min_price or '',
        'max_price': max_price or '',
        'total_count': products.count(),
    }
    return render(request, 'store/products.html', context)


def category_products(request, slug):
    """
    Shortcut route to filter cases by Category slug.
    """
    category = get_object_or_404(Category, slug=slug)
    products = Product.objects.filter(category=category, is_available=True)
    categories = Category.objects.all()
    iphone_models = IPhoneModel.objects.all()

    context = {
        'products': products,
        'categories': categories,
        'iphone_models': iphone_models,
        'selected_category': category,
        'total_count': products.count(),
    }
    return render(request, 'store/products.html', context)


def model_products(request, model_id):
    """
    Shortcut route to filter cases by iPhone Model ID.
    """
    model_obj = get_object_or_404(IPhoneModel, id=model_id)
    products = Product.objects.filter(iphone_model=model_obj, is_available=True)
    categories = Category.objects.all()
    iphone_models = IPhoneModel.objects.all()

    context = {
        'products': products,
        'categories': categories,
        'iphone_models': iphone_models,
        'selected_model': model_obj,
        'total_count': products.count(),
    }
    return render(request, 'store/products.html', context)


def search(request):
    """
    Search view to find iPhone cases matching product name, iPhone model, or category.
    """
    query = request.GET.get('q', '').strip()
    products = Product.objects.filter(is_available=True)

    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query) |
            Q(iphone_model__name__icontains=query) |
            Q(category__name__icontains=query)
        ).distinct()
    else:
        products = Product.objects.none()

    context = {
        'products': products,
        'search_query': query,
        'total_count': products.count(),
        'categories': Category.objects.all(),
        'iphone_models': IPhoneModel.objects.all(),
    }
    return render(request, 'store/products.html', context)


def product_detail(request, slug):
    """
    Detailed product showcase with large image, specs, stock info, and related products.
    """
    product = get_object_or_404(
        Product.objects.select_related(
            'category',
            'iphone_model',
        ).prefetch_related('gallery_images'),
        slug=slug,
    )
    related_products = Product.objects.filter(
        Q(category=product.category) | Q(iphone_model=product.iphone_model),
        is_available=True
    ).exclude(id=product.id)[:4]

    is_in_wishlist = False
    if request.user.is_authenticated:
        is_in_wishlist = Wishlist.objects.filter(user=request.user, product=product).exists()

    context = {
        'product': product,
        'gallery_images': [
            {
                'url': product.image.url,
                'alt_text': product.name,
            },
            *[
                {
                    'url': gallery_image.image.url,
                    'alt_text': gallery_image.alt_text or product.name,
                }
                for gallery_image in product.gallery_images.all()
            ],
        ] if product.image else [],
        'related_products': related_products,
        'is_in_wishlist': is_in_wishlist,
    }
    return render(request, 'store/product_detail.html', context)


# ==========================================
# SHOPPING CART VIEWS
# ==========================================

def cart_view(request):
    """
    Display shopping cart with items, pricing summary, and free delivery calculator.
    """
    cart = Cart(request)
    return render(request, 'store/cart.html', {'cart': cart})


def cart_add(request, product_id):
    """
    Add product to cart or increase its quantity.
    """
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id)
    quantity = int(request.POST.get('quantity', 1))

    if not product.is_in_stock:
        messages.error(request, f"Sorry, '{product.name}' is currently out of stock.")
        return redirect('store:product_detail', slug=product.slug)

    cart.add(product=product, quantity=quantity)
    messages.success(request, f"Added {product.name} ({product.iphone_model.name}) to your cart!")

    # Check if user clicked 'Buy Now'
    if request.POST.get('buy_now') == 'true':
        return redirect('store:checkout')

    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER') or 'store:cart'
    return redirect(next_url)


def cart_update(request, product_id):
    """
    Update item quantity directly from the cart page.
    """
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id)
    action = request.POST.get('action')
    quantity = request.POST.get('quantity')

    if action == 'increase':
        cart.add(product=product, quantity=1)
    elif action == 'decrease':
        cart.add(product=product, quantity=-1)
    elif quantity is not None:
        try:
            qty = int(quantity)
            if qty > 0:
                cart.add(product=product, quantity=qty, override_quantity=True)
            else:
                cart.remove(product)
        except ValueError:
            pass

    return redirect('store:cart')


def cart_remove(request, product_id):
    """
    Remove an item completely from the cart.
    """
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id)
    cart.remove(product)
    messages.info(request, f"Removed '{product.name}' from your cart.")
    return redirect('store:cart')


# ==========================================
# WISHLIST VIEWS
# ==========================================

@login_required
def wishlist_view(request):
    """
    Display wishlist items for logged in user.
    """
    items = Wishlist.objects.filter(user=request.user).select_related('product', 'product__iphone_model')
    return render(request, 'store/wishlist.html', {'wishlist_items': items})


@login_required
def wishlist_toggle(request, product_id):
    """
    Add or remove a product from the user's wishlist.
    """
    product = get_object_or_404(Product, id=product_id)
    item, created = Wishlist.objects.get_or_create(user=request.user, product=product)

    if created:
        messages.success(request, f"Saved '{product.name}' to your wishlist!")
    else:
        item.delete()
        messages.info(request, f"Removed '{product.name}' from your wishlist.")

    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER') or 'store:products'
    return redirect(next_url)


# ==========================================
# CHECKOUT & ORDERS
# ==========================================

@login_required
def checkout(request):
    """
    Checkout view requiring user authentication.
    Processes shipping details and creates Order + OrderItems.
    """
    cart = Cart(request)
    if len(cart) == 0:
        messages.warning(request, "Your shopping cart is empty. Add a case first!")
        return redirect('store:products')

    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            try:
                quantities = {
                    int(product_id): item['quantity']
                    for product_id, item in cart.cart.items()
                }
            except (TypeError, ValueError, KeyError):
                messages.error(request, 'Your cart contains invalid items. Please review your cart and try again.')
                return redirect('store:cart')

            if not quantities or any(
                isinstance(quantity, bool)
                or not isinstance(quantity, int)
                or quantity < 1
                for quantity in quantities.values()
            ):
                messages.error(request, 'Your cart contains an invalid quantity. Please review your cart and try again.')
                return redirect('store:cart')

            try:
                with transaction.atomic():
                    products_by_id = {
                        product.pk: product
                        for product in Product.objects.select_for_update()
                        .select_related('iphone_model')
                        .filter(pk__in=quantities)
                    }
                    if len(products_by_id) != len(quantities):
                        raise CheckoutInventoryError(
                            'A product in your cart is no longer available. Please review your cart.'
                        )

                    line_items = []
                    subtotal = Decimal('0.00')
                    for product_id, quantity in quantities.items():
                        product = products_by_id[product_id]
                        if not product.is_available:
                            raise CheckoutInventoryError(
                                f'{product.name} is no longer available. Please remove it from your cart.'
                            )
                        if product.stock < quantity:
                            raise CheckoutInventoryError(
                                f'{product.name} does not have enough stock. Please update your cart.'
                            )

                        current_price = product.final_price
                        try:
                            stored_price = Decimal(cart.cart[str(product_id)]['price'])
                        except (KeyError, InvalidOperation, TypeError, ValueError):
                            raise CheckoutInventoryError(
                                'Your cart contains an invalid price. Please review your cart and try again.'
                            )
                        if stored_price != current_price:
                            cart.cart[str(product_id)]['price'] = str(current_price)
                            cart.save()
                            raise CheckoutInventoryError(
                                'A product price has changed. Your cart was updated; please review it and place your order again.'
                            )

                        line_subtotal = current_price * quantity
                        subtotal += line_subtotal
                        line_items.append((product, quantity, current_price, line_subtotal))

                    shipping_charge = Decimal('0.00') if subtotal == 0 or subtotal >= Decimal('999.00') else Decimal('49.00')
                    order = form.save(commit=False)
                    order.user = request.user
                    order.total_amount = subtotal + shipping_charge
                    order.payment_status = 'COD' if order.payment_method == 'COD' else 'PENDING'
                    order.order_number = f'ORD{timezone.localdate():%Y%m%d}{uuid.uuid4().hex[:10].upper()}'
                    order.save()

                    for product, quantity, price, line_subtotal in line_items:
                        updated = Product.objects.filter(
                            pk=product.pk,
                            is_available=True,
                            stock__gte=quantity,
                            price=product.price,
                            discount_price=product.discount_price,
                        ).update(stock=F('stock') - quantity)
                        if updated != 1:
                            raise CheckoutInventoryError(
                                f'{product.name} availability, price, or stock changed during checkout. Please review your cart and try again.'
                            )
                        OrderItem.objects.create(
                            order=order,
                            product=product,
                            product_name=product.name,
                            iphone_model_name=product.iphone_model.name,
                            price=price,
                            quantity=quantity,
                            subtotal=line_subtotal,
                        )
            except CheckoutInventoryError as error:
                messages.error(request, str(error))
                return redirect('store:checkout')

            cart.clear()
            messages.success(request, f"Thank you! Your order #{order.order_number} has been placed successfully.")
            return redirect('store:order_success', order_number=order.order_number)
    else:
        # Pre-populate form with user details if available
        initial_data = {
            'full_name': f"{request.user.first_name} {request.user.last_name}".strip() or request.user.username,
            'email': request.user.email,
        }
        form = CheckoutForm(initial=initial_data)

    context = {
        'form': form,
        'cart': cart,
    }
    return render(request, 'store/checkout.html', context)


@login_required
def order_success(request, order_number):
    """
    Order confirmation view with full summary and simulated invoice receipt.
    """
    order = get_object_or_404(Order, order_number=order_number)
    # Ensure privacy: only owner or superuser can view
    if request.user.is_authenticated and order.user != request.user and not request.user.is_staff:
        messages.error(request, "Access denied. You can only view your own orders.")
        return redirect('store:home')

    return render(request, 'store/order_success.html', {'order': order})


@login_required
def orders_list(request):
    """
    Customer dashboard displaying past order history.
    """
    orders = Order.objects.filter(user=request.user).prefetch_related('items')
    return render(request, 'store/orders.html', {'orders': orders})


@login_required
def order_detail(request, order_number):
    """
    Detailed tracking view for a specific past order.
    """
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    return render(request, 'store/order_detail.html', {'order': order})


# ==========================================
# USER AUTHENTICATION & PROFILE
# ==========================================

def register_view(request):
    """
    User registration view.
    """
    if request.user.is_authenticated:
        return redirect('store:profile')

    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.save()
            # Automatically log in the user after registration
            login(request, user)
            messages.success(request, f"Welcome to iCaseHub, {user.first_name or user.username}! Your account was created.")
            return redirect('store:profile')
    else:
        form = UserRegisterForm()

    return render(request, 'store/register.html', {'form': form})


def login_view(request):
    """
    User login view with username or email support.
    """
    if request.user.is_authenticated:
        return redirect('store:profile')

    if request.method == 'POST':
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f"Welcome back, {user.first_name or user.username}!")
                next_url = request.GET.get('next') or 'store:profile'
                return redirect(next_url)
        else:
            messages.error(request, "Invalid username or password. Please try again.")
    else:
        form = UserLoginForm()

    return render(request, 'store/login.html', {'form': form})


def logout_view(request):
    """
    Log out view.
    """
    if request.method == 'POST':
        logout(request)
        messages.info(request, "You have been logged out successfully.")
        return redirect('store:home')
    return redirect('store:home')


@login_required
def profile_view(request):
    """
    Customer profile displaying contact information and recent orders.
    """
    recent_orders = Order.objects.filter(user=request.user)[:5]
    wishlist_count = Wishlist.objects.filter(user=request.user).count()

    context = {
        'recent_orders': recent_orders,
        'wishlist_count': wishlist_count,
    }
    return render(request, 'store/profile.html', context)


# ==========================================
# STATIC & ACADEMIC INFO VIEWS
# ==========================================

def about_view(request):
    """
    About Us page explaining the academic MCA mini project context.
    """
    return render(request, 'store/about.html')


def contact_view(request):
    """
    Contact Us page with inquiry form and store information.
    """
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            ContactInquiry.objects.create(**form.cleaned_data)
            messages.success(request, "Thank you! Your message has been received. Our team will get back to you shortly.")
            return redirect('store:contact')
    else:
        form = ContactForm()
    return render(request, 'store/contact.html', {'form': form})
