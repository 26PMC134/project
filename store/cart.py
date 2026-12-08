from decimal import Decimal
from django.conf import settings
from .models import Product


class Cart:
    """
    Session-based shopping cart for iCaseHub.
    Enables guest users and logged-in users to manage items in their cart.
    """
    def __init__(self, request):
        self.session = request.session
        cart = self.session.get('cart')
        if not cart:
            cart = self.session['cart'] = {}
        self.cart = cart

    def add(self, product, quantity=1, override_quantity=False):
        """
        Add a product to the cart or update its quantity.
        """
        product_id = str(product.id)
        if product_id not in self.cart:
            self.cart[product_id] = {
                'quantity': 0,
                'price': str(product.final_price),
            }

        if override_quantity:
            self.cart[product_id]['quantity'] = quantity
        else:
            self.cart[product_id]['quantity'] += quantity

        # Enforce max stock constraint
        if self.cart[product_id]['quantity'] > product.stock:
            self.cart[product_id]['quantity'] = product.stock

        if self.cart[product_id]['quantity'] <= 0:
            self.remove(product)
        else:
            self.save()

    def remove(self, product):
        """
        Remove a product from the cart.
        """
        product_id = str(product.id)
        if product_id in self.cart:
            del self.cart[product_id]
            self.save()

    def save(self):
        """
        Mark the session as modified so Django saves it.
        """
        self.session.modified = True

    def clear(self):
        """
        Empty the shopping cart.
        """
        self.session['cart'] = {}
        self.save()

    def __iter__(self):
        """
        Iterate over the items in the cart and retrieve products from the database.
        """
        product_ids = self.cart.keys()
        products = Product.objects.filter(id__in=product_ids)
        cart_copy = {k: v.copy() for k, v in self.cart.items()}

        for product in products:
            item = cart_copy[str(product.id)]
            item['product'] = product
            item['price'] = Decimal(item['price'])
            item['total_price'] = item['price'] * item['quantity']
            # Calculate savings
            original_price = product.price
            item['savings'] = max(Decimal('0.00'), (original_price - item['price']) * item['quantity'])
            yield item

    def __len__(self):
        """
        Count total number of individual items in the cart.
        """
        return sum(item['quantity'] for item in self.cart.values())

    def get_subtotal(self):
        """
        Calculate total price of all items before delivery fee.
        """
        return sum(Decimal(item['price']) * item['quantity'] for item in self.cart.values())

    def get_total_savings(self):
        """
        Calculate total savings compared to original retail prices.
        """
        total_savings = Decimal('0.00')
        product_ids = self.cart.keys()
        products = {p.id: p for p in Product.objects.filter(id__in=product_ids)}
        for p_id_str, item in self.cart.items():
            p = products.get(int(p_id_str))
            if p and p.discount_price and p.discount_price < p.price:
                diff = (p.price - p.discount_price) * item['quantity']
                total_savings += diff
        return total_savings

    def get_shipping_charge(self):
        """
        Delivery is free if subtotal is >= ₹999; otherwise ₹49 flat rate.
        """
        subtotal = self.get_subtotal()
        if subtotal == 0 or subtotal >= Decimal('999.00'):
            return Decimal('0.00')
        return Decimal('49.00')

    def get_grand_total(self):
        """
        Grand total payable amount = Subtotal + Shipping.
        """
        return self.get_subtotal() + self.get_shipping_charge()
