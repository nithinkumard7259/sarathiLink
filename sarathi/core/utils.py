# core/utils.py
import qrcode
from io import BytesIO
import base64
from urllib.parse import quote

def generate_upi_qr_code(upi_id, name, amount=None, order_id=None):
    """
    Generate UPI QR code for payment
    
    UPI URI Format: upi://pay?pa=UPI_ID&pn=NAME&am=AMOUNT&cu=INR&tn=NOTE
    """
    # Base UPI URL
    upi_url = f"upi://pay?pa={upi_id}&pn={quote(name)}&cu=INR"
    
    # Add amount if specified
    if amount:
        upi_url += f"&am={amount}"
    
    # Add order ID if specified
    if order_id:
        upi_url += f"&tn={quote(f'Payment for Booking #{order_id}')}"
    
    # Generate QR code
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4
    )
    qr.add_data(upi_url)
    qr.make(fit=True)
    
    # Create image
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Convert to base64
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    qr_base64 = base64.b64encode(buffer.getvalue()).decode()
    
    return {
        'qr_code': qr_base64,
        'upi_url': upi_url,
        'upi_id': upi_id
    }


def generate_payment_qr(upi_id, amount, order_id, name="Transport Service"):
    """Generate QR code for payment with amount"""
    return generate_upi_qr_code(upi_id, name, amount, order_id)