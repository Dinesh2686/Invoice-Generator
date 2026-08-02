import customtkinter as ctk
from tkinter import messagebox, ttk
import os
from config.db_config import DatabaseConnection
from controllers.billing_controller import BillingController
from utils.pdf_generator import PDFInvoiceEngine as Engine

class MainDashboard(ctk.CTk):
    def __init__(self, user_session):
        super().__init__()
        self.session = user_session
        self.title(f"ERP Enterprise Management Console - Active Session: {self.session['name']} ({self.session['role']})")
        self.geometry("1280x768")
        self.cart = []
        self.build_layout_engine()

    def build_layout_engine(self):
        # 1. Left Navigation Sidebar
        self.sidebar = ctk.CTkFrame(self, width=220, corner_radius=0)
        self.sidebar.pack(side="left", fill="y")
        
        brand_lbl = ctk.CTkLabel(self.sidebar, text="⚡ CORE ERP", font=("Helvetica", 20, "bold"))
        brand_lbl.pack(pady=25, padx=20)

        nav_billing = ctk.CTkButton(self.sidebar, text="Point of Sale (POS)", fg_color="transparent", text_color=("gray10", "gray90"), anchor="w", command=lambda: self.switch_tab("POS"))
        nav_billing.pack(fill="x", padx=10, pady=4)

        nav_products = ctk.CTkButton(self.sidebar, text="Product Master", fg_color="transparent", text_color=("gray10", "gray90"), anchor="w", command=lambda: self.switch_tab("Products"))
        nav_products.pack(fill="x", padx=10, pady=4)

        # 2. Main Tabbed Notebook Container
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(side="right", fill="both", expand=True, padx=10, pady=10)

        self.init_pos_workspace()
        self.init_product_workspace()

    def switch_tab(self, target):
        if target == "POS":
            self.notebook.select(0)
        elif target == "Products":
            self.notebook.select(1)

    def init_pos_workspace(self):
        self.pos_tab = ctk.CTkFrame(self.notebook)
        self.notebook.add(self.pos_tab, text="POS Register")

        # Split UI Panel Regions: Left Input Parameters Form, Right Live Cart Treeview Grid matrix
        left_pane = ctk.CTkFrame(self.pos_tab, width=400)
        left_pane.pack(side="left", fill="both", padx=10, pady=10, expand=False)

        right_pane = ctk.CTkFrame(self.pos_tab)
        right_pane.pack(side="right", fill="both", padx=10, pady=10, expand=True)

        # Form Controls Definitions 
        ctk.CTkLabel(left_pane, text="CUSTOMER PHONE", font=("Helvetica", 12, "bold")).pack(pady=(10,2), anchor="w", padx=15)
        self.cust_phone = ctk.CTkEntry(left_pane, width=350)
        self.cust_phone.pack(pady=5, padx=15)

        ctk.CTkLabel(left_pane, text="PRODUCT BARCODE / SKU", font=("Helvetica", 12, "bold")).pack(pady=(10,2), anchor="w", padx=15)
        self.prod_code = ctk.CTkEntry(left_pane, width=350)
        self.prod_code.pack(pady=5, padx=15)

        ctk.CTkLabel(left_pane, text="QUANTITY", font=("Helvetica", 12, "bold")).pack(pady=(10,2), anchor="w", padx=15)
        self.prod_qty = ctk.CTkEntry(left_pane, width=350)
        self.prod_qty.insert(0, "1")
        self.prod_qty.pack(pady=5, padx=15)

        add_item_btn = ctk.CTkButton(left_pane, text="Append to Order", command=self.append_to_cart_buffer)
        add_item_btn.pack(pady=20, padx=15, fill="x")

        # Payment options selection controls layout elements
        ctk.CTkLabel(left_pane, text="PAYMENT MODE", font=("Helvetica", 12, "bold")).pack(pady=(10,2), anchor="w", padx=15)
        self.payment_mode_dropdown = ctk.CTkOptionMenu(left_pane, values=["Cash", "UPI", "Card"])
        self.payment_mode_dropdown.pack(pady=5, padx=15, fill="x")

        # Overall GST percentage field
        ctk.CTkLabel(left_pane, text="OVERALL GST %", font=("Helvetica", 12, "bold")).pack(pady=(10,2), anchor="w", padx=15)
        self.bill_gst_entry = ctk.CTkEntry(left_pane, width=350)
        self.bill_gst_entry.insert(0, "18")
        self.bill_gst_entry.pack(pady=5, padx=15)
        self.bill_gst_entry.bind("<KeyRelease>", lambda event: self.update_cart_totals())

        checkout_btn = ctk.CTkButton(left_pane, text="💳 Process Transaction & Print", fg_color="#10B981", hover_color="#059669", font=("Helvetica", 14, "bold"), command=self.execute_checkout)
        checkout_btn.pack(pady=30, padx=15, fill="x")

        # Data-Grid Presentation Layout definitions using deep framework trees (GST removed)
        self.cart_tree = ttk.Treeview(right_pane, columns=("ID", "Name", "Qty", "Rate", "Total"), show="headings")
        for col in ("ID", "Name", "Qty", "Rate", "Total"):
            self.cart_tree.heading(col, text=col)
            self.cart_tree.column(col, width=100 if col not in ["Name"] else 220)
        self.cart_tree.pack(fill="both", expand=True, padx=5, pady=5)

        # Summary Frame below Treeview
        summary_frame = ctk.CTkFrame(right_pane, height=80)
        summary_frame.pack(fill="x", padx=5, pady=5)

        # Left side action buttons
        self.remove_item_btn = ctk.CTkButton(summary_frame, text="🗑️ Remove Item", fg_color="#EF4444", hover_color="#DC2626", width=120, command=self.remove_selected_cart_item)
        self.remove_item_btn.pack(side="left", padx=10, pady=10)

        # Right side totals panel
        totals_panel = ctk.CTkFrame(summary_frame, fg_color="transparent")
        totals_panel.pack(side="right", padx=15, pady=5)

        self.lbl_total_items = ctk.CTkLabel(totals_panel, text="Total Items: 0", font=("Helvetica", 12, "bold"))
        self.lbl_total_items.pack(side="left", padx=10)

        self.lbl_subtotal = ctk.CTkLabel(totals_panel, text="Sub-Total: ₹0.00", font=("Helvetica", 12, "bold"))
        self.lbl_subtotal.pack(side="left", padx=10)

        self.lbl_total_gst = ctk.CTkLabel(totals_panel, text="Total GST (18.0%): ₹0.00", font=("Helvetica", 12, "bold"))
        self.lbl_total_gst.pack(side="left", padx=10)

        self.lbl_grand_total = ctk.CTkLabel(totals_panel, text="Grand Total: ₹0.00", font=("Helvetica", 14, "bold"), text_color="#10B981")
        self.lbl_grand_total.pack(side="left", padx=15)

    def append_to_cart_buffer(self):
        barcode = self.prod_code.get().strip()
        qty_str = self.prod_qty.get().strip()

        if not barcode or not qty_str.isdigit() or int(qty_str) <= 0:
            messagebox.showwarning("Validation Error", "Please fill in a valid product identifier and a positive quantity.")
            return

        qty = int(qty_str)
        product_rows = DatabaseConnection.execute_query("SELECT id, name, selling_price, current_stock FROM products WHERE barcode = %s OR product_code = %s", (barcode, barcode))
        
        if not product_rows:
            messagebox.showerror("Error", "SKU Reference Identity sequence not found within registered items.")
            return

        prod = product_rows[0]
        if prod['current_stock'] < qty:
            messagebox.showerror("Inventory Lock", f"Out of stock. Maximum available: {prod['current_stock']}")
            return

        rate = float(prod['selling_price'])
        total = rate * qty

        self.cart.append({"product_id": prod['id'], "name": prod['name'], "qty": qty, "price": rate})
        self.cart_tree.insert("", "end", values=(prod['id'], prod['name'], qty, f"{rate:.2f}", f"{total:.2f}"))
        
        # Clear entries for next scan workflow acceleration
        self.prod_code.delete(0, 'end')
        self.prod_qty.delete(0, 'end')
        self.prod_qty.insert(0, "1")

        # Update running totals below items
        self.update_cart_totals()

    def execute_checkout(self):
        phone = self.cust_phone.get().strip()
        if not phone or not self.cart:
            messagebox.showwarning("Error", "The cart configuration is empty or the required customer profiles are missing parameters.")
            return

        cust_rows = DatabaseConnection.execute_query("SELECT id FROM customers WHERE phone_number = %s", (phone,))
        if not cust_rows:
            # Inline Customer profile rapid creation strategy setup execution
            customer_id = DatabaseConnection.execute_query(
                "INSERT INTO customers (name, phone_number) VALUES (%s, %s)", 
                (f"Walk-in Client ({phone[-4:]})", phone), 
                commit=True
            )
        else:
            customer_id = cust_rows[0]['id']

        # Get overall GST percentage
        gst_pct_str = self.bill_gst_entry.get().strip()
        try:
            gst_pct = float(gst_pct_str) if gst_pct_str else 0.0
        except ValueError:
            gst_pct = 18.0

        try:
            mode = self.payment_mode_dropdown.get()
            invoice_num = BillingController.process_sale_transaction(
                customer_id=customer_id,
                cart_items=self.cart,
                discount_val=0.0,
                discount_type="Absolute",
                payment_mode=mode,
                user_id=self.session['id'],
                overall_gst_pct=gst_pct
            )
            
            # Fire the ReportLab engine to generate the PDF
            pdf_path = Engine.compile_pdf_invoice(invoice_num)
            
            # Auto-open PDF to preview and print
            try:
                os.startfile(os.path.abspath(pdf_path))
            except Exception as e:
                pass
                
            messagebox.showinfo("Success", f"Transaction Saved Successfully.\nInvoice Generated: {pdf_path}")
            
            # Reset UI States contextually 
            self.cart.clear()
            for i in self.cart_tree.get_children():
                self.cart_tree.delete(i)
            self.cust_phone.delete(0, 'end')

            # Reset running totals below items
            self.update_cart_totals()
            
        except Exception as err:
            messagebox.showerror("Transaction Crashing Error", f"Execution Engine aborted: {err}")

    def remove_selected_cart_item(self):
        selection = self.cart_tree.selection()
        if not selection:
            messagebox.showwarning("Selection Required", "Please select an item in the cart to remove.")
            return
            
        selected_item = selection[0]
        item_index = self.cart_tree.index(selected_item)
        
        if 0 <= item_index < len(self.cart):
            self.cart.pop(item_index)
            self.cart_tree.delete(selected_item)
            self.update_cart_totals()

    def update_cart_totals(self):
        sub_total = 0.0
        total_qty = 0
        
        for item in self.cart:
            qty = item['qty']
            price = item['price']
            sub_total += price * qty
            total_qty += qty
            
        # Get overall GST percentage
        gst_pct_str = self.bill_gst_entry.get().strip()
        try:
            gst_pct = float(gst_pct_str) if gst_pct_str else 0.0
        except ValueError:
            gst_pct = 0.0
            
        total_gst = sub_total * (gst_pct / 100.0)
        grand_total = sub_total + total_gst
        
        self.lbl_total_items.configure(text=f"Total Items: {total_qty}")
        self.lbl_subtotal.configure(text=f"Sub-Total: ₹{sub_total:.2f}")
        self.lbl_total_gst.configure(text=f"Total GST ({gst_pct:.1f}%): ₹{total_gst:.2f}")
        self.lbl_grand_total.configure(text=f"Grand Total: ₹{grand_total:.2f}")

    def init_product_workspace(self):
        self.prod_tab = ctk.CTkFrame(self.notebook)
        self.notebook.add(self.prod_tab, text="Inventory Registry Control")
        
        # Selected product tracker
        self.selected_product_id = None
        
        # Split UI Panel: Left Form Pane (scrollable) and Right Table Pane
        left_pane = ctk.CTkFrame(self.prod_tab, width=400)
        left_pane.pack(side="left", fill="both", padx=10, pady=10, expand=False)
        
        right_pane = ctk.CTkFrame(self.prod_tab)
        right_pane.pack(side="right", fill="both", padx=10, pady=10, expand=True)
        
        # Title of Left Form Pane
        form_title = ctk.CTkLabel(left_pane, text="PRODUCT MANAGE FORM", font=("Helvetica", 14, "bold"))
        form_title.pack(pady=10, padx=10)
        
        # Scrollable form container
        form_scroll = ctk.CTkScrollableFrame(left_pane, width=360, height=450)
        form_scroll.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Form fields
        ctk.CTkLabel(form_scroll, text="PRODUCT CODE / SKU *", font=("Helvetica", 11, "bold")).pack(anchor="w", padx=10, pady=(5,0))
        self.sku_entry = ctk.CTkEntry(form_scroll, width=320)
        self.sku_entry.pack(padx=10, pady=2)
        
        ctk.CTkLabel(form_scroll, text="BARCODE", font=("Helvetica", 11, "bold")).pack(anchor="w", padx=10, pady=(5,0))
        self.barcode_entry = ctk.CTkEntry(form_scroll, width=320)
        self.barcode_entry.pack(padx=10, pady=2)
        
        ctk.CTkLabel(form_scroll, text="PRODUCT NAME *", font=("Helvetica", 11, "bold")).pack(anchor="w", padx=10, pady=(5,0))
        self.name_entry = ctk.CTkEntry(form_scroll, width=320)
        self.name_entry.pack(padx=10, pady=2)
        
        ctk.CTkLabel(form_scroll, text="BRAND", font=("Helvetica", 11, "bold")).pack(anchor="w", padx=10, pady=(5,0))
        self.brand_entry = ctk.CTkEntry(form_scroll, width=320)
        self.brand_entry.pack(padx=10, pady=2)
        
        ctk.CTkLabel(form_scroll, text="UNIT", font=("Helvetica", 11, "bold")).pack(anchor="w", padx=10, pady=(5,0))
        self.unit_entry = ctk.CTkEntry(form_scroll, width=320)
        self.unit_entry.insert(0, "Pcs")
        self.unit_entry.pack(padx=10, pady=2)
        
        ctk.CTkLabel(form_scroll, text="PURCHASE PRICE *", font=("Helvetica", 11, "bold")).pack(anchor="w", padx=10, pady=(5,0))
        self.pur_price_entry = ctk.CTkEntry(form_scroll, width=320)
        self.pur_price_entry.pack(padx=10, pady=2)
        
        ctk.CTkLabel(form_scroll, text="SELLING PRICE *", font=("Helvetica", 11, "bold")).pack(anchor="w", padx=10, pady=(5,0))
        self.sell_price_entry = ctk.CTkEntry(form_scroll, width=320)
        self.sell_price_entry.pack(padx=10, pady=2)
        
        ctk.CTkLabel(form_scroll, text="GST PERCENTAGE *", font=("Helvetica", 11, "bold")).pack(anchor="w", padx=10, pady=(5,0))
        self.gst_entry = ctk.CTkEntry(form_scroll, width=320)
        self.gst_entry.insert(0, "18")
        self.gst_entry.pack(padx=10, pady=2)
        
        ctk.CTkLabel(form_scroll, text="HSN CODE", font=("Helvetica", 11, "bold")).pack(anchor="w", padx=10, pady=(5,0))
        self.hsn_entry = ctk.CTkEntry(form_scroll, width=320)
        self.hsn_entry.pack(padx=10, pady=2)
        
        ctk.CTkLabel(form_scroll, text="CURRENT STOCK *", font=("Helvetica", 11, "bold")).pack(anchor="w", padx=10, pady=(5,0))
        self.stock_entry = ctk.CTkEntry(form_scroll, width=320)
        self.stock_entry.insert(0, "0")
        self.stock_entry.pack(padx=10, pady=2)
        
        ctk.CTkLabel(form_scroll, text="MINIMUM STOCK *", font=("Helvetica", 11, "bold")).pack(anchor="w", padx=10, pady=(5,0))
        self.min_stock_entry = ctk.CTkEntry(form_scroll, width=320)
        self.min_stock_entry.insert(0, "5")
        self.min_stock_entry.pack(padx=10, pady=2)
        
        # Action Buttons frame inside left pane
        btn_frame = ctk.CTkFrame(left_pane)
        btn_frame.pack(fill="x", padx=10, pady=10)
        
        self.save_btn = ctk.CTkButton(btn_frame, text="Save Product", fg_color="#10B981", hover_color="#059669", command=self.save_product)
        self.save_btn.pack(side="top", fill="x", pady=5)
        
        self.clear_btn = ctk.CTkButton(btn_frame, text="Clear Form", command=self.clear_product_form)
        self.clear_btn.pack(side="left", expand=True, fill="x", padx=(0,5), pady=5)
        
        self.delete_btn = ctk.CTkButton(btn_frame, text="Delete", fg_color="#EF4444", hover_color="#DC2626", command=self.delete_product)
        self.delete_btn.pack(side="right", expand=True, fill="x", padx=(5,0), pady=5)
        
        # Right Pane: Data Table & Search
        search_frame = ctk.CTkFrame(right_pane)
        search_frame.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkLabel(search_frame, text="Search SKU / Name:", font=("Helvetica", 12, "bold")).pack(side="left", padx=5)
        self.search_entry = ctk.CTkEntry(search_frame, width=250)
        self.search_entry.pack(side="left", padx=5, pady=5)
        self.search_entry.bind("<KeyRelease>", lambda event: self.load_products_to_treeview())
        
        # Table Scroll and Treeview
        table_container = ctk.CTkFrame(right_pane)
        table_container.pack(fill="both", expand=True, padx=5, pady=5)
        
        cols = ("ID", "Code", "Barcode", "Name", "Brand", "Selling Price", "GST", "Stock")
        self.prod_tree = ttk.Treeview(table_container, columns=cols, show="headings")
        for col in cols:
            self.prod_tree.heading(col, text=col)
            self.prod_tree.column(col, width=80 if col not in ["Name", "Barcode"] else 150)
        
        scrollbar = ttk.Scrollbar(table_container, orient="vertical", command=self.prod_tree.yview)
        self.prod_tree.configure(yscrollcommand=scrollbar.set)
        
        self.prod_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        self.prod_tree.bind("<<TreeviewSelect>>", self.on_product_select)
        
        # Load initially
        self.load_products_to_treeview()

    def load_products_to_treeview(self):
        # Clear current tree view list
        for i in self.prod_tree.get_children():
            self.prod_tree.delete(i)
            
        search_query = self.search_entry.get().strip()
        if search_query:
            query = """SELECT id, product_code, barcode, name, brand, unit, purchase_price, selling_price, gst_percentage, hsn_code, current_stock, minimum_stock 
                       FROM products 
                       WHERE product_code LIKE %s OR name LIKE %s OR brand LIKE %s"""
            params = (f"%{search_query}%", f"%{search_query}%", f"%{search_query}%")
        else:
            query = """SELECT id, product_code, barcode, name, brand, unit, purchase_price, selling_price, gst_percentage, hsn_code, current_stock, minimum_stock 
                       FROM products"""
            params = ()
            
        try:
            rows = DatabaseConnection.execute_query(query, params)
            for r in rows:
                self.prod_tree.insert("", "end", values=(
                    r['id'],
                    r['product_code'],
                    r['barcode'] or "",
                    r['name'],
                    r['brand'] or "",
                    f"{r['selling_price']:.2f}",
                    f"{r['gst_percentage']}%",
                    r['current_stock']
                ))
        except Exception as e:
            messagebox.showerror("Database Error", f"Failed to retrieve catalog: {e}")

    def on_product_select(self, event):
        selection = self.prod_tree.selection()
        if not selection:
            return
        
        item_id = self.prod_tree.item(selection[0])['values'][0]
        try:
            rows = DatabaseConnection.execute_query("SELECT * FROM products WHERE id = %s", (item_id,))
            if rows:
                prod = rows[0]
                self.selected_product_id = prod['id']
                
                # Clear and insert into form
                self.sku_entry.delete(0, 'end')
                self.sku_entry.insert(0, prod['product_code'])
                
                self.barcode_entry.delete(0, 'end')
                self.barcode_entry.insert(0, prod['barcode'] or "")
                
                self.name_entry.delete(0, 'end')
                self.name_entry.insert(0, prod['name'])
                
                self.brand_entry.delete(0, 'end')
                self.brand_entry.insert(0, prod['brand'] or "")
                
                self.unit_entry.delete(0, 'end')
                self.unit_entry.insert(0, prod['unit'] or "")
                
                self.pur_price_entry.delete(0, 'end')
                self.pur_price_entry.insert(0, f"{prod['purchase_price']:.2f}")
                
                self.sell_price_entry.delete(0, 'end')
                self.sell_price_entry.insert(0, f"{prod['selling_price']:.2f}")
                
                self.gst_entry.delete(0, 'end')
                self.gst_entry.insert(0, f"{prod['gst_percentage']}")
                
                self.hsn_entry.delete(0, 'end')
                self.hsn_entry.insert(0, prod['hsn_code'] or "")
                
                self.stock_entry.delete(0, 'end')
                self.stock_entry.insert(0, prod['current_stock'])
                
                self.min_stock_entry.delete(0, 'end')
                self.min_stock_entry.insert(0, prod['minimum_stock'])
                
                self.save_btn.configure(text="Update Product", fg_color="#F59E0B", hover_color="#D97706")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load product details: {e}")

    def clear_product_form(self):
        self.selected_product_id = None
        
        self.sku_entry.delete(0, 'end')
        self.barcode_entry.delete(0, 'end')
        self.name_entry.delete(0, 'end')
        self.brand_entry.delete(0, 'end')
        
        self.unit_entry.delete(0, 'end')
        self.unit_entry.insert(0, "Pcs")
        
        self.pur_price_entry.delete(0, 'end')
        self.sell_price_entry.delete(0, 'end')
        
        self.gst_entry.delete(0, 'end')
        self.gst_entry.insert(0, "18")
        
        self.hsn_entry.delete(0, 'end')
        
        self.stock_entry.delete(0, 'end')
        self.stock_entry.insert(0, "0")
        
        self.min_stock_entry.delete(0, 'end')
        self.min_stock_entry.insert(0, "5")
        
        self.save_btn.configure(text="Save Product", fg_color="#10B981", hover_color="#059669")
        self.prod_tree.selection_remove(self.prod_tree.selection())

    def save_product(self):
        sku = self.sku_entry.get().strip()
        barcode = self.barcode_entry.get().strip() or None
        name = self.name_entry.get().strip()
        brand = self.brand_entry.get().strip() or None
        unit = self.unit_entry.get().strip() or "Pcs"
        pur_price = self.pur_price_entry.get().strip()
        sell_price = self.sell_price_entry.get().strip()
        gst = self.gst_entry.get().strip()
        hsn = self.hsn_entry.get().strip() or None
        stock = self.stock_entry.get().strip()
        min_stock = self.min_stock_entry.get().strip()
        
        if not sku or not name or not pur_price or not sell_price or not gst or not stock or not min_stock:
            messagebox.showwarning("Validation Error", "Please fill in all required (*) fields.")
            return
            
        try:
            pur_val = float(pur_price)
            sell_val = float(sell_price)
            gst_val = float(gst)
            stock_val = int(stock)
            min_stock_val = int(min_stock)
        except ValueError:
            messagebox.showwarning("Validation Error", "Please enter valid numeric values for prices, GST, and stock quantities.")
            return

        try:
            if self.selected_product_id:
                # Update mode
                query = """UPDATE products 
                           SET product_code=%s, barcode=%s, name=%s, brand=%s, unit=%s, purchase_price=%s, selling_price=%s, gst_percentage=%s, hsn_code=%s, current_stock=%s, minimum_stock=%s 
                           WHERE id=%s"""
                params = (sku, barcode, name, brand, unit, pur_val, sell_val, gst_val, hsn, stock_val, min_stock_val, self.selected_product_id)
                DatabaseConnection.execute_query(query, params, commit=True)
                messagebox.showinfo("Success", "Product updated successfully.")
            else:
                # Add Mode
                query = """INSERT INTO products (product_code, barcode, name, brand, unit, purchase_price, selling_price, gst_percentage, hsn_code, current_stock, minimum_stock) 
                           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"""
                params = (sku, barcode, name, brand, unit, pur_val, sell_val, gst_val, hsn, stock_val, min_stock_val)
                DatabaseConnection.execute_query(query, params, commit=True)
                messagebox.showinfo("Success", "Product added successfully.")
                
            self.clear_product_form()
            self.load_products_to_treeview()
        except Exception as e:
            messagebox.showerror("Database Error", f"Failed to save product: {e}")

    def delete_product(self):
        if not self.selected_product_id:
            messagebox.showwarning("Selection Required", "Please select a product from the table first.")
            return
            
        confirm = messagebox.askyesno("Confirm Deletion", "Are you sure you want to delete this product from the inventory ledger?")
        if not confirm:
            return
            
        try:
            DatabaseConnection.execute_query("DELETE FROM products WHERE id = %s", (self.selected_product_id,), commit=True)
            messagebox.showinfo("Success", "Product deleted successfully.")
            self.clear_product_form()
            self.load_products_to_treeview()
        except Exception as e:
            messagebox.showerror("Database Error", f"Failed to delete product: {e}")