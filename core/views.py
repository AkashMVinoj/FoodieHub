from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from menu.models import FoodItem, Category, Restaurant, Order, OrderItem, Review
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.db import models
from django.conf import settings
import json
import datetime
import razorpay

# Initialize Razorpay client
razorpay_client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

# Home Page
def index(request):
    """Home page view"""
    # Get featured items (latest 3 items)
    featured_items = FoodItem.objects.filter(is_available=True)[:3]
    categories = Category.objects.all()[:4]
    
    context = {
        'featured_items': featured_items,
        'categories': categories,
    }
    return render(request, 'core/index.html', context)


# Restaurant Signup
def restaurant_signup(request):
    """Restaurant signup page"""
    if request.method == 'POST':
        # Get form data
        restaurant_name = request.POST.get('restaurant_name')
        restaurant_type = request.POST.get('restaurant_type')
        address = request.POST.get('address')
        city = request.POST.get('city')
        state = request.POST.get('state')
        phone = request.POST.get('phone')
        cuisine = request.POST.get('cuisine')
        owner_name = request.POST.get('owner_name')
        username = request.POST.get('username')
        email = request.POST.get('email')
        password1 = request.POST.get('password1')
        password2 = request.POST.get('password2')
        terms = request.POST.get('terms')
        
        # Validation
        if password1 != password2:
            messages.error(request, 'Passwords do not match!')
            return render(request, 'core/restaurant_signup.html')
        
        if len(password1) < 8:
            messages.error(request, 'Password must be at least 8 characters!')
            return render(request, 'core/restaurant_signup.html')
        
        if not terms:
            messages.error(request, 'You must agree to Terms & Conditions!')
            return render(request, 'core/restaurant_signup.html')
        
        # Check if username exists
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already taken!')
            return render(request, 'core/restaurant_signup.html')
        
        # Check if email exists
        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered!')
            return render(request, 'core/restaurant_signup.html')
        
        try:
            # Create user
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password1,
                first_name=owner_name
            )
            
            # Create restaurant
            Restaurant.objects.create(
                user=user,
                name=restaurant_name,
                restaurant_type=restaurant_type,
                address=address,
                city=city,
                state=state,
                phone=phone,
                cuisine=cuisine
            )
            
            messages.success(request, 'Registration successful! You can now login.')
            return redirect('restaurant_login')
            
        except Exception as e:
            messages.error(request, f'Error creating account: {str(e)}')
            return render(request, 'core/restaurant_signup.html')
    
    return render(request, 'core/restaurant_signup.html')


# Restaurant Login
def restaurant_login(request):
    """Restaurant login page"""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        # Authenticate user
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            # Check if user has a restaurant profile
            try:
                restaurant = Restaurant.objects.get(user=user)
                # Login the user
                login(request, user)
                messages.success(request, f'Welcome back, {restaurant.name}!')
                # Redirect to dashboard
                return redirect('restaurant_dashboard')
            except Restaurant.DoesNotExist:
                messages.error(request, 'You do not have a restaurant account. Please register first.')
                return render(request, 'core/restaurant_login.html')
        else:
            messages.error(request, 'Invalid username or password!')
            return render(request, 'core/restaurant_login.html')
    
    return render(request, 'core/restaurant_login.html')


# Restaurant Dashboard (Protected)
@login_required(login_url='restaurant_login')
def restaurant_dashboard(request):
    """Restaurant dashboard"""
    try:
        restaurant = Restaurant.objects.get(user=request.user)
    except Restaurant.DoesNotExist:
        messages.error(request, 'Restaurant profile not found!')
        return redirect('restaurant_login')
    
    # Get restaurant's food items
    food_items = FoodItem.objects.filter(restaurant=restaurant)[:5]
    
    # Get pending orders for this restaurant
    pending_orders = Order.objects.filter(restaurant=restaurant, status='pending')[:5]
    
    # Get active orders
    active_orders = Order.objects.filter(
        restaurant=restaurant, 
        status__in=['confirmed', 'preparing', 'ready']
    )[:5]
    
    # Calculate today's revenue
    today = datetime.date.today()
    today_orders = Order.objects.filter(
        restaurant=restaurant, 
        created_at__date=today
    )
    today_revenue = sum(order.total for order in today_orders)
    
    context = {
        'restaurant': restaurant,
        'food_items': food_items,
        'pending_orders': pending_orders,
        'active_orders': active_orders,
        'today_orders': today_orders.count(),
        'today_revenue': today_revenue,
        'total_customers': Order.objects.filter(restaurant=restaurant).values('customer_phone').distinct().count(),
    }
    return render(request, 'core/restaurant_dashboard.html', context)


# Restaurant Logout
def restaurant_logout(request):
    """Restaurant logout"""
    logout(request)
    messages.success(request, 'Logged out successfully!')
    return redirect('restaurant_login')


# Restaurant Menu Management
@login_required(login_url='restaurant_login')
def restaurant_menu(request):
    """Restaurant menu management page"""
    try:
        restaurant = Restaurant.objects.get(user=request.user)
    except Restaurant.DoesNotExist:
        messages.error(request, 'Restaurant profile not found!')
        return redirect('restaurant_login')
    
    # Get ONLY food items for this restaurant
    food_items = FoodItem.objects.filter(restaurant=restaurant).order_by('-created_at')
    categories = Category.objects.all()
    
    context = {
        'restaurant': restaurant,
        'food_items': food_items,
        'categories': categories,
    }
    return render(request, 'core/restaurant_menu.html', context)


@login_required(login_url='restaurant_login')
def restaurant_menu_add(request):
    """Add new menu item"""
    
    # Get the restaurant for the logged-in user
    try:
        restaurant = Restaurant.objects.get(user=request.user)
    except Restaurant.DoesNotExist:
        messages.error(request, 'Restaurant profile not found!')
        return redirect('restaurant_dashboard')
    
    if request.method == 'POST':
        # Get form data
        name = request.POST.get('name')
        category_id = request.POST.get('category')
        description = request.POST.get('description', '')
        price = request.POST.get('price')
        is_available = request.POST.get('is_available') == 'on'
        
        # Validation
        if not name:
            messages.error(request, 'Please enter an item name!')
            return redirect('restaurant_menu_add')
        
        if not category_id:
            messages.error(request, 'Please select a category!')
            return redirect('restaurant_menu_add')
        
        if not price:
            messages.error(request, 'Please enter a price!')
            return redirect('restaurant_menu_add')
        
        try:
            # Convert price to float
            price = str(price).replace('$', '').strip()
            price = float(price)
            
            if price <= 0:
                messages.error(request, 'Price must be greater than 0!')
                return redirect('restaurant_menu_add')
            
            # Get the category by ID
            category = Category.objects.get(id=category_id)
            
            # Create food item with restaurant association
            food_item = FoodItem(
                restaurant=restaurant,
                category=category,
                name=name,
                description=description,
                price=price,
                is_available=is_available
            )
            
            # Handle image upload
            if 'image' in request.FILES:
                food_item.image = request.FILES['image']
            
            food_item.save()
            
            messages.success(request, f'"{name}" added successfully to {restaurant.name}!')
            return redirect('restaurant_menu')
            
        except ValueError:
            messages.error(request, 'Invalid price format! Please enter a valid number (e.g., 4.99)')
            return redirect('restaurant_menu_add')
        except Category.DoesNotExist:
            messages.error(request, 'Selected category does not exist!')
            return redirect('restaurant_menu_add')
        except Exception as e:
            messages.error(request, f'Error adding item: {str(e)}')
            return redirect('restaurant_menu_add')
    
    # GET request - show form with categories
    categories = Category.objects.all()
    
    # If no categories exist, create some default ones
    if categories.count() == 0:
        default_categories = [
            {"name": "Fresh Juices", "friendly_name": "Fresh Juices"},
            {"name": "Milkshakes", "friendly_name": "Milkshakes"},
            {"name": "Smoothies", "friendly_name": "Smoothies"},
            {"name": "Coffee", "friendly_name": "Coffee"},
            {"name": "Tea", "friendly_name": "Tea"},
            {"name": "Burgers", "friendly_name": "Burgers"},
            {"name": "Pizza", "friendly_name": "Pizza"},
            {"name": "Desserts", "friendly_name": "Desserts"},
        ]
        for cat in default_categories:
            Category.objects.create(name=cat["name"], friendly_name=cat["friendly_name"])
        categories = Category.objects.all()
        messages.info(request, 'Default categories have been created!')
    
    context = {
        'categories': categories,
        'restaurant': restaurant,
    }
    return render(request, 'core/restaurant_menu_add.html', context)


@login_required(login_url='restaurant_login')
def restaurant_menu_edit(request, item_id):
    """Edit menu item"""
    try:
        restaurant = Restaurant.objects.get(user=request.user)
    except Restaurant.DoesNotExist:
        messages.error(request, 'Restaurant profile not found!')
        return redirect('restaurant_login')
    
    item = get_object_or_404(FoodItem, id=item_id, restaurant=restaurant)
    
    if request.method == 'POST':
        # Update item
        item.name = request.POST.get('name')
        item.category_id = request.POST.get('category')
        item.description = request.POST.get('description')
        item.price = request.POST.get('price')
        item.is_available = request.POST.get('is_available') == 'on'
        item.save()
        
        messages.success(request, 'Menu item updated successfully!')
        return redirect('restaurant_menu')
    
    categories = Category.objects.all()
    context = {
        'item': item,
        'categories': categories,
    }
    return render(request, 'core/restaurant_menu_edit.html', context)


@login_required(login_url='restaurant_login')
def restaurant_menu_delete(request, item_id):
    """Delete menu item"""
    try:
        restaurant = Restaurant.objects.get(user=request.user)
    except Restaurant.DoesNotExist:
        messages.error(request, 'Restaurant profile not found!')
        return redirect('restaurant_login')
    
    item = get_object_or_404(FoodItem, id=item_id, restaurant=restaurant)
    item.delete()
    messages.success(request, 'Menu item deleted successfully!')
    return redirect('restaurant_menu')


# Restaurant Orders
@login_required(login_url='restaurant_login')
def restaurant_orders(request):
    """Restaurant orders page"""
    try:
        restaurant = Restaurant.objects.get(user=request.user)
    except Restaurant.DoesNotExist:
        messages.error(request, 'Restaurant profile not found!')
        return redirect('restaurant_login')
    
    # Get orders for this restaurant
    orders = Order.objects.filter(restaurant=restaurant).order_by('-created_at')
    
    context = {
        'restaurant': restaurant,
        'orders': orders,
    }
    return render(request, 'core/restaurant_orders.html', context)


@login_required(login_url='restaurant_login')
def update_order_status(request, order_id):
    """Update order status (accept/reject)"""
    if request.method == 'POST':
        try:
            restaurant = Restaurant.objects.get(user=request.user)
            order = Order.objects.get(id=order_id, restaurant=restaurant)
            
            new_status = request.POST.get('status')
            if new_status in ['confirmed', 'rejected', 'preparing', 'ready', 'delivered']:
                order.status = new_status
                order.save()
                
                if new_status == 'confirmed':
                    messages.success(request, f'Order #{order.order_number} accepted! Customer can now proceed to payment.')
                elif new_status == 'rejected':
                    messages.warning(request, f'Order #{order.order_number} rejected')
                else:
                    messages.success(request, f'Order #{order.order_number} status updated to {new_status}')
            else:
                messages.error(request, 'Invalid status')
                
        except (Restaurant.DoesNotExist, Order.DoesNotExist):
            messages.error(request, 'Order not found')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
            
    return redirect('restaurant_dashboard')


@login_required(login_url='restaurant_login')
def update_order_status_api(request, order_id):
    """API endpoint to update order status"""
    if request.method == 'POST':
        try:
            restaurant = Restaurant.objects.get(user=request.user)
            order = Order.objects.get(id=order_id, restaurant=restaurant)
            
            data = json.loads(request.body)
            new_status = data.get('status')
            
            if new_status in ['confirmed', 'rejected', 'preparing', 'ready', 'delivered']:
                order.status = new_status
                order.save()
                
                return JsonResponse({
                    'success': True,
                    'status': order.status,
                    'message': f'Order #{order.order_number} updated to {order.get_status_display()}'
                })
            else:
                return JsonResponse({'success': False, 'error': 'Invalid status'})
                
        except (Restaurant.DoesNotExist, Order.DoesNotExist):
            return JsonResponse({'success': False, 'error': 'Order not found'})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})


# Customer Views
def customer_menu(request):
    """Customer menu page - shows only restaurants added by owners"""
    # Get only restaurants that are open
    restaurants = Restaurant.objects.filter(is_open=True).order_by('name')
    
    context = {
        'restaurants': restaurants,
        'restaurant_count': restaurants.count(),
    }
    return render(request, 'core/customer_menu.html', context)


def restaurant_customer_menu(request, restaurant_id):
    """Display restaurant menu for customers (legacy view - not used with AJAX)"""
    try:
        restaurant = Restaurant.objects.get(id=restaurant_id)
        # Get food items for this restaurant
        menu_items = FoodItem.objects.filter(restaurant=restaurant, is_available=True)
    except Restaurant.DoesNotExist:
        messages.error(request, 'Restaurant not found!')
        return redirect('customer_menu')
    
    context = {
        'restaurant': restaurant,
        'menu_items': menu_items,
    }
    return render(request, 'core/restaurant_customer_menu.html', context)


def my_orders(request):
    """My orders page"""
    return render(request, 'core/my_orders.html')


def order_confirmation(request, order_id):
    """Order confirmation page - only after payment success"""
    try:
        order = Order.objects.get(id=order_id)
        
        # Only show confirmation if payment is paid
        if order.payment_status != 'paid':
            # If not paid, redirect to payment or status page
            if order.status == 'confirmed':
                return redirect('create_order_payment', order_id=order.id)
            else:
                return redirect('order_status', order_id=order.id)
                
    except Order.DoesNotExist:
        messages.error(request, 'Order not found!')
        return redirect('customer_menu')
    
    context = {
        'order': order,
    }
    return render(request, 'core/order_confirmation.html', context)


def order_status(request, order_id):
    """Order status page - waiting for restaurant confirmation"""
    try:
        order = Order.objects.get(id=order_id)
        
        # If order is already confirmed, redirect to payment
        if order.status == 'confirmed':
            return redirect('create_order_payment', order_id=order.id)
        # If order is rejected, redirect to menu with message
        elif order.status == 'rejected':
            messages.error(request, 'Restaurant rejected your order. Please try another restaurant.')
            return redirect('customer_menu')
        # If order is already paid, redirect to confirmation
        elif order.payment_status == 'paid':
            return redirect('order_confirmation', order_id=order.id)
            
    except Order.DoesNotExist:
        messages.error(request, 'Order not found!')
        return redirect('customer_menu')
    
    context = {
        'order': order,
    }
    return render(request, 'core/order_status.html', context)


# API Views
def get_restaurant_menu(request, restaurant_id):
    """AJAX view to get restaurant menu items"""
    try:
        restaurant = Restaurant.objects.get(id=restaurant_id)
        
        # Get food items
        items = FoodItem.objects.filter(
            restaurant=restaurant, 
            is_available=True
        )
        
        # Build response manually to handle image URLs
        items_list = []
        for item in items:
            item_data = {
                'id': item.id,
                'name': item.name,
                'description': item.description,
                'price': float(item.price),
            }
            
            # Handle image URL properly
            if item.image and hasattr(item.image, 'url'):
                try:
                    item_data['image_url'] = request.build_absolute_uri(item.image.url)
                except:
                    item_data['image_url'] = None
            else:
                item_data['image_url'] = None
                
            items_list.append(item_data)
        
        return JsonResponse({
            'success': True,
            'items': items_list,
            'restaurant_name': restaurant.name
        })
        
    except Restaurant.DoesNotExist:
        return JsonResponse({
            'success': False, 
            'error': 'Restaurant not found'
        })
    except Exception as e:
        return JsonResponse({
            'success': False, 
            'error': str(e)
        })


@csrf_exempt
def api_place_order(request):
    """API endpoint to place an order"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            cart = data.get('cart', [])
            
            if not cart:
                return JsonResponse({'success': False, 'error': 'Cart is empty'})
            
            # Store customer phone in session for later order lookup
            request.session['customer_phone'] = data.get('customerPhone')
            
            # Get restaurant from first item
            first_item = cart[0]
            restaurant_id = first_item.get('restaurantId')
            
            # Extract restaurant ID from item ID format (restaurantId_itemId)
            if '_' in first_item.get('id', ''):
                restaurant_id = first_item['id'].split('_')[0]
            
            try:
                restaurant = Restaurant.objects.get(id=restaurant_id)
            except Restaurant.DoesNotExist:
                return JsonResponse({'success': False, 'error': 'Restaurant not found'})
            
            # Calculate totals
            subtotal = sum(float(item['price']) * int(item['quantity']) for item in cart)
            delivery_fee = 2.99
            total = subtotal + delivery_fee
            
            # Create order with status 'pending' (waiting for restaurant acceptance)
            order = Order.objects.create(
                restaurant=restaurant,
                customer_name=data.get('customerName'),
                customer_phone=data.get('customerPhone'),
                customer_address=data.get('customerAddress'),
                delivery_instructions=data.get('deliveryInstructions', ''),
                subtotal=subtotal,
                delivery_fee=delivery_fee,
                total=total,
                status='pending',           # Waiting for restaurant
                payment_status='pending',   # Waiting for payment
                payment_method='razorpay'
            )
            
            # Create order items
            for item in cart:
                OrderItem.objects.create(
                    order=order,
                    item_name=item['name'],
                    quantity=int(item['quantity']),
                    price=float(item['price'])
                )
            
            return JsonResponse({
                'success': True,
                'order_id': order.id,
                'order_number': order.order_number,
                'message': 'Order placed! Waiting for restaurant confirmation.',
                'redirect_url': f'/order-status/{order.id}/'  # Redirect to status page
            })
            
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})


def get_order_status(request, order_id):
    """API endpoint to get order status"""
    try:
        order = Order.objects.get(id=order_id)
        return JsonResponse({
            'success': True,
            'order_id': order.id,
            'order_number': order.order_number,
            'status': order.status,
            'status_display': order.get_status_display(),
            'payment_status': order.payment_status
        })
    except Order.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Order not found'})


@csrf_exempt
def api_submit_review(request):
    """API endpoint to submit a review"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            
            restaurant = Restaurant.objects.get(id=data.get('restaurant_id'))
            
            review = Review.objects.create(
                restaurant=restaurant,
                customer_name=data.get('customer_name'),
                customer_phone=data.get('customer_phone', ''),
                rating=data.get('rating'),
                comment=data.get('comment')
            )
            
            return JsonResponse({
                'success': True,
                'review_id': review.id
            })
            
        except Restaurant.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Restaurant not found'})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})


def get_user_orders(request):
    """API endpoint to get orders for the current user (by phone number)"""
    try:
        # Get orders from session or phone number
        phone = request.session.get('customer_phone')
        
        if not phone:
            return JsonResponse({'success': True, 'orders': []})
        
        orders = Order.objects.filter(customer_phone=phone).order_by('-created_at')
        
        orders_data = []
        for order in orders:
            # Get order items
            items = []
            for item in order.items.all():
                items.append({
                    'name': item.item_name,
                    'quantity': item.quantity,
                    'price': float(item.price),
                    'total': float(item.total)
                })
            
            orders_data.append({
                'id': order.id,
                'number': order.order_number,
                'restaurant': {
                    'name': order.restaurant.name,
                    'city': order.restaurant.city,
                    'phone': order.restaurant.phone
                },
                'items': items,
                'subtotal': float(order.subtotal),
                'delivery_fee': float(order.delivery_fee),
                'total': float(order.total),
                'status': order.status,
                'status_display': order.get_status_display(),
                'created_at': order.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'formatted_date': order.created_at.strftime('%b %d, %I:%M %p')
            })
        
        return JsonResponse({
            'success': True,
            'orders': orders_data
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


# Restaurant Dashboard Pages
@login_required(login_url='restaurant_login')
def restaurant_analytics(request):
    """Restaurant analytics page"""
    try:
        restaurant = Restaurant.objects.get(user=request.user)
    except Restaurant.DoesNotExist:
        messages.error(request, 'Restaurant profile not found!')
        return redirect('restaurant_login')
    
    context = {
        'restaurant': restaurant,
    }
    return render(request, 'core/restaurant_analytics.html', context)


@login_required(login_url='restaurant_login')
def restaurant_reviews(request):
    """Restaurant reviews page"""
    try:
        restaurant = Restaurant.objects.get(user=request.user)
    except Restaurant.DoesNotExist:
        messages.error(request, 'Restaurant profile not found!')
        return redirect('restaurant_login')
    
    # Get all reviews for this restaurant
    reviews = Review.objects.filter(restaurant=restaurant).order_by('-created_at')
    
    # Calculate average rating
    avg_rating = reviews.aggregate(models.Avg('rating'))['rating__avg'] or 0
    
    # Calculate rating counts
    rating_counts = {}
    for i in range(1, 6):
        rating_counts[str(i)] = reviews.filter(rating=i).count()
    
    context = {
        'restaurant': restaurant,
        'reviews': reviews,
        'avg_rating': avg_rating,
        'rating_counts': rating_counts,
    }
    return render(request, 'core/restaurant_reviews.html', context)


@login_required(login_url='restaurant_login')
def restaurant_profile(request):
    """Restaurant profile page"""
    try:
        restaurant = Restaurant.objects.get(user=request.user)
    except Restaurant.DoesNotExist:
        messages.error(request, 'Restaurant profile not found!')
        return redirect('restaurant_login')
    
    if request.method == 'POST':
        # Update profile logic here
        restaurant.name = request.POST.get('name', restaurant.name)
        restaurant.phone = request.POST.get('phone', restaurant.phone)
        restaurant.address = request.POST.get('address', restaurant.address)
        restaurant.city = request.POST.get('city', restaurant.city)
        restaurant.state = request.POST.get('state', restaurant.state)
        restaurant.save()
        messages.success(request, 'Profile updated successfully!')
        return redirect('restaurant_profile')
    
    context = {
        'restaurant': restaurant,
    }
    return render(request, 'core/restaurant_profile.html', context)


@login_required(login_url='restaurant_login')
def restaurant_payments(request):
    """Restaurant payments page"""
    try:
        restaurant = Restaurant.objects.get(user=request.user)
    except Restaurant.DoesNotExist:
        messages.error(request, 'Restaurant profile not found!')
        return redirect('restaurant_login')
    
    context = {
        'restaurant': restaurant,
    }
    return render(request, 'core/restaurant_payments.html', context)


@login_required(login_url='restaurant_login')
def restaurant_settings(request):
    """Restaurant settings page"""
    try:
        restaurant = Restaurant.objects.get(user=request.user)
    except Restaurant.DoesNotExist:
        messages.error(request, 'Restaurant profile not found!')
        return redirect('restaurant_login')
    
    if request.method == 'POST':
        # Update settings logic here
        restaurant.is_open = request.POST.get('is_open') == 'on'
        restaurant.save()
        messages.success(request, 'Settings updated successfully!')
        return redirect('restaurant_settings')
    
    context = {
        'restaurant': restaurant,
    }
    return render(request, 'core/restaurant_settings.html', context)


# Test data creator
def create_test_data(request):
    """Create test restaurant user"""
    # Delete existing test user if exists
    User.objects.filter(username='testrestaurant').delete()
    
    # Create new user
    user = User.objects.create_user(
        username='testrestaurant',
        email='test@restaurant.com',
        password='test12345',
        first_name='Test',
        last_name='Owner'
    )
    
    # Create restaurant
    restaurant = Restaurant.objects.create(
        user=user,
        name='Test Restaurant',
        restaurant_type='fast_food',
        address='123 Test St',
        city='Test City',
        state='TS',
        phone='1234567890',
        cuisine='american'
    )
    
    # Create sample food items
    category, _ = Category.objects.get_or_create(name="Main Course")
    
    FoodItem.objects.create(
        restaurant=restaurant,
        category=category,
        name="Test Burger",
        description="Delicious test burger",
        price=9.99,
        is_available=True
    )
    
    FoodItem.objects.create(
        restaurant=restaurant,
        category=category,
        name="Test Fries",
        description="Crispy test fries",
        price=4.99,
        is_available=True
    )
    
    messages.success(request, 'Test data created! Username: testrestaurant, Password: test12345')
    return redirect('restaurant_login')


def get_order_details(request, order_id):
    """API endpoint to get order details for review"""
    try:
        order = Order.objects.get(id=order_id)
        return JsonResponse({
            'success': True,
            'restaurant_id': order.restaurant.id,
            'restaurant_name': order.restaurant.name,
            'customer_name': order.customer_name,
            'customer_phone': order.customer_phone
        })
    except Order.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Order not found'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


# Payment Views
def create_order_payment(request, order_id):
    """Create Razorpay order for payment"""
    try:
        order = Order.objects.get(id=order_id)
        
        # Only allow payment if order is confirmed by restaurant
        if order.status != 'confirmed':
            if order.status == 'pending':
                messages.info(request, 'Please wait for restaurant to confirm your order.')
                return redirect('order_status', order_id=order.id)
            else:
                messages.error(request, 'Order cannot be paid.')
                return redirect('customer_menu')
        
        # Calculate amount in paise (1 INR = 100 paise)
        amount = int(order.total * 100)
        
        # Create Razorpay order
        razorpay_order = razorpay_client.order.create({
            'amount': amount,
            'currency': 'INR',
            'payment_capture': '1'
        })
        
        # Save razorpay order id to order
        order.razorpay_order_id = razorpay_order['id']
        order.save()
        
        context = {
            'order': order,
            'razorpay_order_id': razorpay_order['id'],
            'razorpay_key_id': settings.RAZORPAY_KEY_ID,
            'amount': amount,
            'currency': 'INR',
            'callback_url': f'/payment/callback/{order.id}/'
        }
        
        return render(request, 'core/payment.html', context)
        
    except Order.DoesNotExist:
        messages.error(request, 'Order not found!')
        return redirect('customer_menu')
    except Exception as e:
        messages.error(request, f'Error creating payment: {str(e)}')
        return redirect('customer_menu')


@csrf_exempt
def payment_callback(request, order_id):
    """Handle payment callback after Razorpay payment"""
    if request.method == 'POST':
        try:
            payment_id = request.POST.get('razorpay_payment_id', '')
            razorpay_order_id = request.POST.get('razorpay_order_id', '')
            signature = request.POST.get('razorpay_signature', '')
            
            # Verify payment signature
            params_dict = {
                'razorpay_order_id': razorpay_order_id,
                'razorpay_payment_id': payment_id,
                'razorpay_signature': signature
            }
            
            # Verify signature
            razorpay_client.utility.verify_payment_signature(params_dict)
            
            # Update order status
            order = Order.objects.get(id=order_id, razorpay_order_id=razorpay_order_id)
            order.payment_status = 'paid'
            order.payment_id = payment_id
            order.status = 'confirmed'  # Also set status to confirmed after payment
            order.save()
            
            messages.success(request, 'Payment successful! Your order has been confirmed.')
            return redirect('order_confirmation', order_id=order.id)
            
        except razorpay.errors.SignatureVerificationError:
            messages.error(request, 'Payment verification failed!')
            return redirect('payment_failed', order_id=order_id)
        except Exception as e:
            messages.error(request, f'Payment error: {str(e)}')
            return redirect('payment_failed', order_id=order_id)
    
    return redirect('customer_menu')


@csrf_exempt
def payment_webhook(request):
    """Webhook to handle Razorpay events (optional)"""
    if request.method == 'POST':
        data = json.loads(request.body)
        # Handle different events like payment.captured, payment.failed etc.
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'error'})


def payment_success(request, order_id):
    """Payment success page"""
    try:
        order = Order.objects.get(id=order_id)
        context = {
            'order': order
        }
        return render(request, 'core/payment_success.html', context)
    except Order.DoesNotExist:
        messages.error(request, 'Order not found!')
        return redirect('customer_menu')


def payment_failed(request, order_id):
    """Payment failed page"""
    try:
        order = Order.objects.get(id=order_id)
        context = {
            'order': order
        }
        return render(request, 'core/payment_failed.html', context)
    except Order.DoesNotExist:
        messages.error(request, 'Order not found!')
        return redirect('customer_menu')