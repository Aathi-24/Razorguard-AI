async function startPayment() {

    const amount =
        parseFloat(
            document.getElementById("amount").value
        );

    const customerId =
        document.getElementById("customerId").value.trim();

    const deviceId =
        document.getElementById("deviceId").value.trim();

    const status =
        document.getElementById("status");


    if (!amount || amount <= 0) {
        status.innerText = "Please enter a valid amount.";
        return;
    }

    if (!customerId) {
        status.innerText = "Please enter a customer ID.";
        return;
    }

    if (!deviceId) {
        status.innerText = "Please enter a device ID.";
        return;
    }


    status.innerText = "Creating Razorpay order...";


    try {

        const response = await fetch(
            "/payments/create-order",
            {
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    amount: amount,
                    customer_id: customerId,
                    device_id: deviceId
                })
            }
        );


        const data = await response.json();


        if (!response.ok) {
            throw new Error(
                data.detail || "Failed to create order."
            );
        }


        status.innerText =
            "Opening Razorpay Checkout...";


        const options = {

            key: data.key_id,

            amount: data.amount,

            currency: data.currency,

            name: "RazorGuard AI",

            description:
                "AI Risk Investigation Test Payment",

            order_id: data.order_id,


            handler: function (response) {

                status.innerText =
                    "Payment completed. Waiting for risk investigation...";

                console.log(
                    "Payment ID:",
                    response.razorpay_payment_id
                );

                console.log(
                    "Order ID:",
                    response.razorpay_order_id
                );

                console.log(
                    "Signature:",
                    response.razorpay_signature
                );
            },


            prefill: {
                email: customerId
            },


            theme: {
                color: "#111827"
            }
        };


        const razorpay =
            new Razorpay(options);


        razorpay.on(
            "payment.failed",
            function (response) {

                console.log(
                    "Payment failed:",
                    response.error
                );

                status.innerText =
                    "Payment failed. Check the backend risk investigation.";
            }
        );


        razorpay.open();


    } catch (error) {

        console.error(error);

        status.innerText =
            "Error: " + error.message;
    }
}