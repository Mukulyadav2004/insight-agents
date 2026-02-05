"""
Inventory Rules - Business Logic for Stock Management

Provides deterministic rules for inventory alerts and thresholds.
"""

# Default thresholds (can be overridden per product)
DEFAULT_LOW_STOCK_THRESHOLD = 10
DEFAULT_OVERSTOCK_THRESHOLD = 500
DEFAULT_DAYS_OF_INVENTORY_TARGET = 30


def is_low_stock(current_quantity: int, threshold: int = DEFAULT_LOW_STOCK_THRESHOLD) -> bool:
    """
    Check if a product is running low on stock.
    """
    return current_quantity <= threshold


def is_overstock(current_quantity: int, threshold: int = DEFAULT_OVERSTOCK_THRESHOLD) -> bool:
    """
    Check if a product has too much inventory.
    """
    return current_quantity >= threshold


def calculate_days_of_inventory(current_quantity: int, daily_sales_rate: float) -> float:
    """
    Calculate how many days the current inventory will last.
    Formula: Current Quantity / Daily Sales Rate
    """
    if daily_sales_rate <= 0:
        return float('inf')  # No sales means inventory lasts forever
    return round(current_quantity / daily_sales_rate, 1)


def get_reorder_recommendation(
    current_quantity: int,
    daily_sales_rate: float,
    lead_time_days: int = 7,
    safety_stock_days: int = 14
) -> dict:
    """
    Generate a reorder recommendation based on stock levels and sales velocity.
    
    Returns:
        dict with 'should_reorder', 'urgency', and 'recommended_quantity'
    """
    days_remaining = calculate_days_of_inventory(current_quantity, daily_sales_rate)
    reorder_point = (lead_time_days + safety_stock_days) * daily_sales_rate
    
    if current_quantity <= reorder_point:
        # Calculate quantity to order (target 60 days of inventory)
        target_inventory = 60 * daily_sales_rate
        recommended_qty = max(0, round(target_inventory - current_quantity))
        
        urgency = "HIGH" if days_remaining < lead_time_days else "MEDIUM"
        
        return {
            "should_reorder": True,
            "urgency": urgency,
            "days_remaining": days_remaining,
            "recommended_quantity": recommended_qty
        }
    
    return {
        "should_reorder": False,
        "urgency": "NONE",
        "days_remaining": days_remaining,
        "recommended_quantity": 0
    }
