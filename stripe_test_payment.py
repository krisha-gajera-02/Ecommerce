import stripe
from dotenv import load_dotenv

# Stripe test secret key (sandbox)
stripe.api_key = "STRIPE_WEBHOOK_SECRET"

def make_test_payment():
    """
    Simulates a payment in Stripe sandbox (test mode)
    """

    try:
        # Create a PaymentIntent (represents a money transfer)
        payment_intent = stripe.PaymentIntent.create(
            amount=10000,  # amount in smallest currency unit (10000 = ₹100)
            currency="inr",
            payment_method_types=["card"],
            description="Sandbox test payment",
        )

        print("PaymentIntent created")
        print("ID:", payment_intent.id)
        print("Client Secret:", payment_intent.client_secret)

        # Confirm payment using a test card
        confirmed_payment = stripe.PaymentIntent.confirm(
            payment_intent.id,
            payment_method="pm_card_visa"
        )

        print("\nPayment confirmed successfully!")
        print("Status:", confirmed_payment.status)

    except stripe.error.StripeError as e:
        print("Stripe error:", e)

if __name__ == "__main__":
    make_test_payment()