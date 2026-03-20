from django.contrib import admin
from .models import Category, FoodItem, Restaurant, Order, OrderItem, Review

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'friendly_name']
    search_fields = ['name']

@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):
    list_display = ['name', 'user', 'city', 'cuisine', 'is_open', 'joined_date']
    list_filter = ['is_open', 'cuisine', 'city']
    search_fields = ['name', 'address', 'phone']
    list_editable = ['is_open']
    readonly_fields = ['joined_date']
    fieldsets = (
        ('User Information', {
            'fields': ('user', 'name', 'phone', 'image')
        }),
        ('Location Details', {
            'fields': ('address', 'city', 'state')
        }),
        ('Business Details', {
            'fields': ('restaurant_type', 'cuisine', 'is_open')
        }),
        ('Timestamps', {
            'fields': ('joined_date',),
            'classes': ('collapse',)
        }),
    )

@admin.register(FoodItem)
class FoodItemAdmin(admin.ModelAdmin):
    list_display = ['name', 'restaurant', 'category', 'price', 'is_available', 'created_at']
    list_filter = ['restaurant', 'category', 'is_available']
    search_fields = ['name', 'description']
    list_editable = ['price', 'is_available']
    readonly_fields = ['created_at', 'updated_at']

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_number', 'restaurant', 'customer_name', 'total', 'status', 'payment_status', 'created_at']
    list_filter = ['status', 'payment_status', 'restaurant']
    search_fields = ['order_number', 'customer_name', 'customer_phone']
    readonly_fields = ['order_number', 'created_at', 'updated_at', 'razorpay_order_id', 'payment_id']
    fieldsets = (
        ('Order Information', {
            'fields': ('order_number', 'restaurant', 'customer_name', 'customer_phone', 'customer_address')
        }),
        ('Order Details', {
            'fields': ('subtotal', 'delivery_fee', 'tax', 'total')
        }),
        ('Status', {
            'fields': ('status', 'payment_status', 'payment_method')
        }),
        ('Payment Details', {
            'fields': ('razorpay_order_id', 'payment_id'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ['order', 'item_name', 'quantity', 'price', 'total']
    list_filter = ['order']
    search_fields = ['item_name']
    readonly_fields = ['order', 'item_name', 'quantity', 'price']

    def total(self, obj):
        return obj.total
    total.short_description = 'Total'

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['restaurant', 'customer_name', 'rating', 'created_at']
    list_filter = ['restaurant', 'rating']
    search_fields = ['customer_name', 'comment']
    readonly_fields = ['created_at']