from django.urls import path
from . import views

urlpatterns = [
    # Home
    path('', views.index, name='home'),
    
    # Restaurant Authentication
    path('restaurant/signup/', views.restaurant_signup, name='restaurant_signup'),
    path('restaurant/login/', views.restaurant_login, name='restaurant_login'),
    path('restaurant/logout/', views.restaurant_logout, name='restaurant_logout'),
    path('restaurant/dashboard/', views.restaurant_dashboard, name='restaurant_dashboard'),
    
    # Restaurant Menu Management
    path('restaurant/menu/', views.restaurant_menu, name='restaurant_menu'),
    path('restaurant/menu/add/', views.restaurant_menu_add, name='restaurant_menu_add'),
    path('restaurant/menu/edit/<int:item_id>/', views.restaurant_menu_edit, name='restaurant_menu_edit'),
    path('restaurant/menu/delete/<int:item_id>/', views.restaurant_menu_delete, name='restaurant_menu_delete'),
    
    # Restaurant Orders
    path('restaurant/orders/', views.restaurant_orders, name='restaurant_orders'),
    path('restaurant/order/<int:order_id>/update/', views.update_order_status, name='update_order_status'),
    
    # Customer Views
    path('menu/', views.customer_menu, name='customer_menu'),
    path('my-orders/', views.my_orders, name='my_orders'),
    path('order-confirmation/<int:order_id>/', views.order_confirmation, name='order_confirmation'),
    
    # API Endpoints (used by AJAX)
    path('api/restaurant/<int:restaurant_id>/menu/', views.get_restaurant_menu, name='api_restaurant_menu'),
    path('api/place-order/', views.api_place_order, name='api_place_order'),
    path('api/order/<int:order_id>/update/', views.update_order_status_api, name='update_order_status_api'),
    
    # Utility
    path('create-test-data/', views.create_test_data, name='create_test_data'),
    path('api/order/<int:order_id>/status/', views.get_order_status, name='get_order_status'),
    # Restaurant Analytics and Settings
    path('restaurant/analytics/', views.restaurant_analytics, name='restaurant_analytics'),
    path('restaurant/reviews/', views.restaurant_reviews, name='restaurant_reviews'),
    path('restaurant/profile/', views.restaurant_profile, name='restaurant_profile'),
    path('restaurant/payments/', views.restaurant_payments, name='restaurant_payments'),
    path('restaurant/settings/', views.restaurant_settings, name='restaurant_settings'),
    path('api/submit-review/', views.api_submit_review, name='api_submit_review'),
    path('api/order/<int:order_id>/details/', views.get_order_details, name='get_order_details'),
    # Payment URLs
    path('payment/<int:order_id>/', views.create_order_payment, name='create_order_payment'),
    path('payment/callback/<int:order_id>/', views.payment_callback, name='payment_callback'),
    path('payment/success/<int:order_id>/', views.payment_success, name='payment_success'),
    path('payment/failed/<int:order_id>/', views.payment_failed, name='payment_failed'),
    path('payment/webhook/', views.payment_webhook, name='payment_webhook'),
    path('order-status/<int:order_id>/', views.order_status, name='order_status'),
    path('api/user/orders/', views.get_user_orders, name='get_user_orders'),
    

]