from io import BytesIO
from tempfile import TemporaryDirectory
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import (
    Category,
    ContactInquiry,
    IPhoneModel,
    Order,
    OrderItem,
    Product,
    ProductGalleryImage,
)


class StorefrontPresentationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='customer',
            email='customer@example.com',
            password='safe-test-password',
        )
        self.category = Category.objects.create(name='Clear Cases')
        self.iphone_model = IPhoneModel.objects.create(
            name='iPhone 17 Pro',
            series='iPhone 17 Series',
        )
        self.product = Product.objects.create(
            name='Clear MagSafe Case',
            description='A clear case for everyday use.',
            price=Decimal('1200.00'),
            discount_price=Decimal('900.00'),
            image='products/clear-case.png',
            category=self.category,
            iphone_model=self.iphone_model,
            stock=5,
            is_featured=True,
            is_available=True,
        )

    def checkout_payload(self, payment_method='COD'):
        return {
            'full_name': 'Test Customer',
            'phone': '9876543210',
            'email': 'customer@example.com',
            'address': '10 Example Street',
            'city': 'Delhi',
            'state': 'Delhi',
            'pincode': '110001',
            'payment_method': payment_method,
        }

    def set_cart(self, quantity, price='900.00'):
        session = self.client.session
        session['cart'] = {
            str(self.product.pk): {
                'quantity': quantity,
                'price': price,
            }
        }
        session.save()
        self.client.force_login(self.user)

    def test_homepage_uses_catalog_counts_and_available_model_series(self):
        response = self.client.get(reverse('store:home'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['product_count'], 1)
        self.assertEqual(response.context['model_count'], 1)
        self.assertContains(response, 'iPhone 17 Series')
        self.assertContains(response, 'Cases in stock')
        self.assertNotContains(response, 'Orders Shipped')

    def test_account_menu_shows_sign_in_options_for_guests(self):
        response = self.client.get(reverse('store:home'))

        self.assertContains(response, 'id="accountMenuBtn"')
        self.assertContains(response, 'aria-expanded="false"')
        self.assertContains(response, reverse('store:login'))
        self.assertContains(response, reverse('store:register'))

    def test_account_menu_separates_authenticated_navigation_and_logout(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('store:home'))

        self.assertContains(response, 'customer@example.com')
        self.assertContains(response, 'My profile')
        self.assertContains(response, 'My orders')
        self.assertContains(response, 'Saved cases')
        self.assertContains(response, 'class="account-trigger-label">customer</span>')
        self.assertContains(response, 'class="account-signout-btn header-signout-btn">Logout</button>')
        self.assertContains(response, 'method="POST"')
        self.assertContains(response, 'name="csrfmiddlewaretoken"')

    def test_account_menu_sign_out_posts_to_logout_view(self):
        self.client.force_login(self.user)

        response = self.client.post(reverse('store:logout'))

        self.assertRedirects(response, reverse('store:home'))
        self.assertNotIn(
            '_auth_user_id',
            self.client.session,
        )

    def test_homepage_features_products_across_all_available_iphone_series(self):
        for generation in range(11, 17):
            model = IPhoneModel.objects.create(
                name=f'iPhone {generation}',
                series=f'iPhone {generation} Series',
            )
            Product.objects.create(
                name=f'Case for iPhone {generation}',
                description='A case for this iPhone generation.',
                price=Decimal('1000.00'),
                image=f'products/iphone-{generation}.png',
                category=self.category,
                iphone_model=model,
                stock=4,
                is_available=True,
            )

        response = self.client.get(reverse('store:home'))

        self.assertEqual(response.status_code, 200)
        featured_series = {
            product.iphone_model.series
            for product in response.context['featured_products']
        }
        self.assertEqual(
            featured_series,
            {f'iPhone {generation} Series' for generation in range(11, 18)},
        )
        self.assertEqual(
            len(response.context['iphone_series_cards']),
            7,
        )

    def test_series_cards_show_product_images_and_filter_the_catalog(self):
        response = self.client.get(reverse('store:home'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            'class="series-showcase-card"',
        )
        self.assertContains(response, 'clear-case.png')
        self.assertContains(response, 'Cases for iPhone 17 Series')

    def test_series_query_filters_catalog_to_matching_iphone_generation(self):
        for generation in range(11, 17):
            model = IPhoneModel.objects.create(
                name=f'iPhone {generation}',
                series=f'iPhone {generation} Series',
            )
            Product.objects.create(
                name=f'Case for iPhone {generation}',
                description='A case for this iPhone generation.',
                price=Decimal('1000.00'),
                image=f'products/iphone-{generation}.png',
                category=self.category,
                iphone_model=model,
                stock=4,
                is_available=True,
            )

        for generation in range(11, 18):
            selected_series = f'iPhone {generation} Series'
            response = self.client.get(
                reverse('store:products'),
                {'series': selected_series},
            )

            self.assertEqual(response.status_code, 200)
            products = list(response.context['products'])
            self.assertTrue(products)
            self.assertTrue(
                all(
                    product.iphone_model.series == selected_series
                    for product in products
                )
            )
            self.assertContains(response, f'Cases for {selected_series}')
            self.assertContains(
                response,
                f'name="series" value="{selected_series}"',
            )

    def test_product_detail_shows_correct_discount_savings(self):
        response = self.client.get(
            reverse('store:product_detail', args=[self.product.slug])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'You save ₹300')
        self.assertNotContains(response, 'verified Apple reviews')

    def test_product_detail_exposes_primary_and_gallery_images(self):
        gallery_image = ProductGalleryImage.objects.create(
            product=self.product,
            image='product_gallery/clear-case-side.png',
            alt_text='Clear case side view',
        )

        response = self.client.get(
            reverse('store:product_detail', args=[self.product.slug])
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [image['alt_text'] for image in response.context['gallery_images']],
            [self.product.name, 'Clear case side view'],
        )
        self.assertContains(response, 'data-gallery-open')
        self.assertContains(response, 'data-hover-zoom-selection')
        self.assertContains(response, 'data-hover-zoom-panel')
        self.assertContains(response, 'Hover to zoom')
        self.assertContains(response, 'data-gallery-next')
        self.assertContains(response, gallery_image.image.name)

    def test_savings_are_zero_without_a_valid_discount(self):
        self.product.discount_price = Decimal('1300.00')

        self.assertEqual(self.product.savings_amount, Decimal('0.00'))

    def test_catalog_disables_add_to_cart_for_out_of_stock_products(self):
        self.product.stock = 0
        self.product.save(update_fields=['stock'])

        response = self.client.get(reverse('store:products'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Out of Stock')
        self.assertContains(response, 'disabled')

    def test_guest_can_add_an_available_product_to_the_session_cart(self):
        response = self.client.post(
            reverse('store:cart_add', args=[self.product.pk]),
            {'quantity': 1},
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            self.client.session['cart'][str(self.product.pk)]['quantity'],
            1,
        )

    def test_checkout_creates_order_and_decrements_stock_atomically(self):
        self.set_cart(quantity=2)

        response = self.client.post(
            reverse('store:checkout'),
            self.checkout_payload(),
        )

        order = Order.objects.get()
        order_item = OrderItem.objects.get(order=order)
        self.assertRedirects(
            response,
            reverse('store:order_success', args=[order.order_number]),
        )
        self.assertEqual(order.payment_status, 'COD')
        self.assertEqual(order.total_amount, Decimal('1800.00'))
        self.assertEqual(order_item.price, Decimal('900.00'))
        self.assertEqual(order_item.subtotal, Decimal('1800.00'))
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 3)
        self.assertEqual(self.client.session['cart'], {})

    def test_checkout_displays_upi_payment_preview_without_claiming_real_payment(self):
        self.set_cart(quantity=1)

        response = self.client.get(reverse('store:checkout'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Choose a UPI app')
        self.assertContains(response, 'Google Pay')
        self.assertContains(response, 'PhonePe')
        self.assertContains(response, 'Amazon Pay')
        self.assertContains(response, 'Order QR Code')
        self.assertContains(response, 'does not request or accept a bank payment')
        self.assertContains(response, 'data-total="949.00"')
        self.assertContains(response, 'id="upiCheckoutPanel" aria-labelledby="upiHeading" hidden')

    def test_checkout_rejects_insufficient_stock_without_creating_order(self):
        self.set_cart(quantity=6)

        response = self.client.post(
            reverse('store:checkout'),
            self.checkout_payload(),
            follow=True,
        )

        self.assertContains(response, 'does not have enough stock')
        self.assertEqual(Order.objects.count(), 0)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 5)
        self.assertEqual(self.client.session['cart'][str(self.product.pk)]['quantity'], 6)

    def test_checkout_rejects_unavailable_products(self):
        self.product.is_available = False
        self.product.save(update_fields=['is_available'])
        self.set_cart(quantity=1)

        response = self.client.post(
            reverse('store:checkout'),
            self.checkout_payload(),
            follow=True,
        )

        self.assertContains(response, 'is no longer available')
        self.assertEqual(Order.objects.count(), 0)

    def test_checkout_updates_changed_price_and_requires_customer_confirmation(self):
        self.product.discount_price = Decimal('800.00')
        self.product.save(update_fields=['discount_price'])
        self.set_cart(quantity=1)

        response = self.client.post(
            reverse('store:checkout'),
            self.checkout_payload(),
            follow=True,
        )

        self.assertContains(response, 'price has changed')
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(
            self.client.session['cart'][str(self.product.pk)]['price'],
            '800.00',
        )
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 5)

        response = self.client.post(
            reverse('store:checkout'),
            self.checkout_payload(),
        )

        order = Order.objects.get()
        self.assertRedirects(
            response,
            reverse('store:order_success', args=[order.order_number]),
        )
        self.assertEqual(order.total_amount, Decimal('849.00'))
        self.assertEqual(order.items.get().price, Decimal('800.00'))

    def test_simulated_online_payment_remains_pending(self):
        self.set_cart(quantity=1)

        response = self.client.post(
            reverse('store:checkout'),
            self.checkout_payload(payment_method='ONLINE'),
        )

        order = Order.objects.get()
        self.assertRedirects(
            response,
            reverse('store:order_success', args=[order.order_number]),
        )
        self.assertEqual(order.payment_status, 'PENDING')

    def test_order_confirmation_requires_authentication(self):
        self.set_cart(quantity=1)
        self.client.post(
            reverse('store:checkout'),
            self.checkout_payload(),
        )
        order = Order.objects.get()
        self.client.logout()

        response = self.client.get(
            reverse('store:order_success', args=[order.order_number]),
        )

        self.assertRedirects(
            response,
            f"{reverse('store:login')}?next={reverse('store:order_success', args=[order.order_number])}",
        )

    def test_contact_form_persists_inquiry_for_staff_follow_up(self):
        response = self.client.post(
            reverse('store:contact'),
            {
                'name': 'Jamie Customer',
                'email': 'jamie@example.com',
                'subject': 'Case compatibility',
                'message': 'Does this case fit my phone?',
            },
        )

        self.assertRedirects(response, reverse('store:contact'))
        inquiry = ContactInquiry.objects.get()
        self.assertEqual(inquiry.name, 'Jamie Customer')
        self.assertEqual(inquiry.email, 'jamie@example.com')
        self.assertEqual(inquiry.subject, 'Case compatibility')
        self.assertFalse(inquiry.is_resolved)

    def test_staff_product_admin_uses_the_custom_workspace(self):
        admin_user = get_user_model().objects.create_superuser(
            username='workspace-admin',
            email='admin@example.com',
            password='safe-test-password',
        )
        self.client.force_login(admin_user)

        response = self.client.get(reverse('admin:store_product_changelist'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Live Stock Sync')
        self.assertContains(response, 'admin_polish.css')
        self.assertContains(response, 'admin_dashboard.js')
        self.assertContains(response, 'STORE MANAGEMENT')
        self.assertContains(response, 'Dashboard')
        self.assertContains(response, 'Inventory')
        self.assertContains(response, 'Log out')
        self.assertContains(response, 'store-nav-active')

        inquiry_response = self.client.get(
            reverse('admin:store_contactinquiry_changelist')
        )
        self.assertEqual(inquiry_response.status_code, 200)
        self.assertContains(inquiry_response, 'Contact inquiries')

        add_product_response = self.client.get(
            reverse('admin:store_product_add')
        )
        self.assertEqual(add_product_response.status_code, 200)
        self.assertContains(add_product_response, 'type="file"')

    def test_staff_can_update_stock_with_server_side_validation(self):
        admin_user = get_user_model().objects.create_superuser(
            username='stock-admin',
            email='stock-admin@example.com',
            password='safe-test-password',
        )
        self.client.force_login(admin_user)
        stock_url = reverse(
            'admin:store_product_quick_stock',
            args=[self.product.pk],
        )

        response = self.client.post(
            stock_url,
            data='{"stock": 8}',
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 8)

        invalid_response = self.client.post(
            stock_url,
            data='{"stock": "invalid"}',
            content_type='application/json',
        )

        self.assertEqual(invalid_response.status_code, 400)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 8)

    def test_staff_can_create_product_with_uploaded_image(self):
        admin_user = get_user_model().objects.create_superuser(
            username='product-admin',
            email='product-admin@example.com',
            password='safe-test-password',
        )
        image_buffer = BytesIO()
        Image.new('RGB', (2, 2), color='navy').save(image_buffer, format='PNG')
        self.client.force_login(admin_user)

        with TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                response = self.client.post(
                    reverse('admin:store_product_add'),
                    {
                        '_save': 'Save',
                        'gallery_images-TOTAL_FORMS': '1',
                        'gallery_images-INITIAL_FORMS': '0',
                        'gallery_images-MIN_NUM_FORMS': '0',
                        'gallery_images-MAX_NUM_FORMS': '1000',
                        'gallery_images-0-position': '0',
                        'name': 'Navy iPhone Case',
                        'description': 'A case created through the admin.',
                        'price': '750.00',
                        'discount_price': '',
                        'image': SimpleUploadedFile(
                            'navy-case.png',
                            image_buffer.getvalue(),
                            content_type='image/png',
                        ),
                        'category': self.category.pk,
                        'iphone_model': self.iphone_model.pk,
                        'stock': '4',
                        'rating': '4.8',
                        'is_featured': 'on',
                        'is_available': 'on',
                    },
                )

                self.assertEqual(response.status_code, 302)
                product = Product.objects.get(name='Navy iPhone Case')
                self.assertTrue(product.image.storage.exists(product.image.name))

    def test_staff_can_update_order_status_from_existing_admin_action(self):
        admin_user = get_user_model().objects.create_superuser(
            username='order-admin',
            email='order-admin@example.com',
            password='safe-test-password',
        )
        order = Order.objects.create(
            order_number='ORD-STATUS-001',
            user=self.user,
            full_name='Test Customer',
            phone='9876543210',
            email='customer@example.com',
            address='10 Example Street',
            city='Delhi',
            state='Delhi',
            pincode='110001',
            total_amount=Decimal('900.00'),
        )
        self.client.force_login(admin_user)

        response = self.client.post(
            reverse('admin:store_order_changelist'),
            {
                'action': 'mark_shipped',
                '_selected_action': [str(order.pk)],
            },
        )

        self.assertEqual(response.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.order_status, 'SHIPPED')

    def test_order_admin_renders_items_without_linked_products(self):
        admin_user = get_user_model().objects.create_superuser(
            username='order-detail-admin',
            email='order-detail-admin@example.com',
            password='safe-test-password',
        )
        order = Order.objects.create(
            order_number='ORD-UNLINKED-001',
            user=self.user,
            full_name='Test Customer',
            phone='9876543210',
            email='customer@example.com',
            address='10 Example Street',
            city='Delhi',
            state='Delhi',
            pincode='110001',
            total_amount=Decimal('100.00'),
        )
        OrderItem.objects.create(
            order=order,
            product=None,
            product_name='Removed catalog product',
            iphone_model_name='iPhone 17 Pro',
            price=Decimal('100.00'),
            quantity=1,
            subtotal=Decimal('100.00'),
        )
        self.client.force_login(admin_user)

        response = self.client.get(
            reverse('admin:store_order_change', args=[order.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Removed catalog product')
        self.assertContains(response, 'thumb-placeholder')

    def test_customer_admin_renders_empty_profile_fields(self):
        get_user_model().objects.create_user(username='empty-profile')
        admin_user = get_user_model().objects.create_superuser(
            username='customer-list-admin',
            email='customer-list-admin@example.com',
            password='safe-test-password',
        )
        self.client.force_login(admin_user)

        response = self.client.get(reverse('admin:auth_user_changelist'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'No name set')
        self.assertContains(response, 'No contact details')
        self.assertContains(response, '0 Orders')

    def test_admin_dashboard_uses_real_store_metrics(self):
        admin_user = get_user_model().objects.create_superuser(
            username='dashboard-admin',
            email='dashboard-admin@example.com',
            password='safe-test-password',
        )
        order = Order.objects.create(
            order_number='ORD-DASHBOARD-001',
            user=self.user,
            full_name='Dashboard Customer',
            phone='9876543210',
            email=self.user.email,
            address='10 Example Street',
            city='Delhi',
            state='Delhi',
            pincode='110001',
            total_amount=Decimal('900.00'),
            payment_method='ONLINE',
            payment_status='PAID',
            order_status='DELIVERED',
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name=self.product.name,
            iphone_model_name=self.iphone_model.name,
            price=Decimal('900.00'),
            quantity=1,
            subtotal=Decimal('900.00'),
        )
        self.client.force_login(admin_user)

        response = self.client.get(reverse('admin:index'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['dashboard_total_products'], 1)
        self.assertEqual(response.context['dashboard_total_orders'], 1)
        self.assertEqual(response.context['dashboard_total_customers'], 1)
        self.assertEqual(response.context['dashboard_paid_revenue'], Decimal('900.00'))
        self.assertEqual(response.context['dashboard_low_stock_count'], 1)
        self.assertContains(response, 'Total products')
        self.assertContains(response, 'Recent orders')
        self.assertContains(response, 'Top-selling products')
        self.assertContains(response, 'Clear MagSafe Case')
        self.assertContains(response, 'Sales reports')
        self.assertContains(response, 'Inventory')
        self.assertContains(response, 'Log out')
        self.assertContains(response, 'admin_polish.css')
        self.assertEqual(
            response.context['dashboard_sales_days'][-1]['total'],
            Decimal('900.00'),
        )

    def test_customer_cannot_open_admin_dashboard(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('admin:index'))

        self.assertRedirects(
            response,
            f"{reverse('admin:login')}?next={reverse('admin:index')}",
        )

    def test_staff_can_manage_product_gallery_images_inline(self):
        admin_user = get_user_model().objects.create_superuser(
            username='gallery-admin',
            email='gallery-admin@example.com',
            password='safe-test-password',
        )
        self.client.force_login(admin_user)

        response = self.client.get(
            reverse('admin:store_product_change', args=[self.product.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Product gallery images')
        self.assertContains(response, 'alt_text')
