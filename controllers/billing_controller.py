import datetime
import uuid
from config.db_config import DatabaseConnection

class BillingController:
    @staticmethod
    def generate_invoice_number():
        unique_suffix = uuid.uuid4().hex[:6].upper()
        return f"INV-{datetime.datetime.now().strftime('%Y%m%d')}-{unique_suffix}"

    @classmethod
    def process_sale_transaction(cls, customer_id, cart_items, discount_val, discount_type, payment_mode, user_id, overall_gst_pct=18.0):
        """
        cart_items schema: list of dicts -> [{"product_id": 1, "qty": 2, "price": 100.00}]
        """
        sub_total = 0.0
        total_gst = 0.0
        
        processed_items = []
        for item in cart_items:
            # Query the latest active inventory details to enforce consistency and prevent stale data tampering
            prod_data = DatabaseConnection.execute_query(
                "SELECT name, current_stock, selling_price, gst_percentage FROM products WHERE id = %s", 
                (item['product_id'],)
            )[0]
            
            if prod_data['current_stock'] < item['qty']:
                raise ValueError(f"Insufficient stock balance for item: {prod_data['name']}. Available: {prod_data['current_stock']}")
            
            qty = item['qty']
            rate = float(prod_data['selling_price'])
            gst_pct = float(overall_gst_pct)
            
            raw_item_total = rate * qty
            gst_amount = raw_item_total * (gst_pct / 100.0)
            cgst = gst_amount / 2.0
            sgst = gst_amount / 2.0
            line_total = raw_item_total + gst_amount
            
            sub_total += raw_item_total
            total_gst += gst_amount
            
            processed_items.append({
                "product_id": item['product_id'],
                "qty": qty,
                "rate": rate,
                "gst_pct": gst_pct,
                "cgst": cgst,
                "sgst": sgst,
                "total": line_total
            })

        discount_amount = 0.0
        if discount_type == "Percentage":
            discount_amount = sub_total * (float(discount_val) / 100.0)
        else:
            discount_amount = float(discount_val)

        grand_total = (sub_total + total_gst) - discount_amount
        invoice_num = cls.generate_invoice_number()

        # Database Transaction Handling
        conn = DatabaseConnection.get_connection()
        cursor = conn.cursor()
        try:
            conn.start_transaction()
            
            # 1. Insert Sales Header
            sales_query = """INSERT INTO sales (invoice_number, customer_id, sub_total, total_gst, discount_amount, grand_total, payment_mode, created_by_user_id) 
                             VALUES (%s, %s, %s, %s, %s, %s, %s, %s)"""
            cursor.execute(sales_query, (invoice_num, customer_id, sub_total, total_gst, discount_amount, grand_total, payment_mode, user_id))
            sale_id = cursor.lastrowid
            
            # 2. Process Line Items and Adjust Inventory Deductions
            for p_item in processed_items:
                item_query = """INSERT INTO sale_items (sale_id, product_id, quantity, rate, gst_percentage, cgst_amount, sgst_amount, total_amount) 
                                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)"""
                cursor.execute(item_query, (sale_id, p_item['product_id'], p_item['qty'], p_item['rate'], p_item['gst_pct'], p_item['cgst'], p_item['sgst'], p_item['total']))
                
                stock_update_query = "UPDATE products SET current_stock = current_stock - %s WHERE id = %s"
                cursor.execute(stock_update_query, (p_item['qty'], p_item['product_id']))
                
            conn.commit()
            return invoice_num
        except Exception as ex:
            conn.rollback()
            raise ex
        finally:
            cursor.close()
            conn.close()