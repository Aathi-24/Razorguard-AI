async function startPayment() {
    const amount = parseFloat(document.getElementById("amount").value);
    const customerId = document.getElementById("customerId").value.trim();
    const deviceId = document.getElementById("deviceId").value.trim();
    const locationEl = document.getElementById("location");
    const location = locationEl ? locationEl.value.trim() : "";
    const status = document.getElementById("status");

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
        const response = await fetch("/payments/create-order", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                amount: amount,
                customer_id: customerId,
                device_id: deviceId,
                location: location || null
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Failed to create order.");
        }

        status.innerText = "Opening Razorpay Checkout...";

        const options = {
            key: data.key_id,
            amount: data.amount,
            currency: data.currency,
            name: "RazorGuard AI",
            description: "AI Risk Investigation Test Payment",
            order_id: data.order_id,
            handler: async function (rzpResponse) {
                status.innerText = "Verifying payment & running AI risk investigation...";
                try {
                    const verifyRes = await fetch("/payments/verify", {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify({
                            razorpay_payment_id: rzpResponse.razorpay_payment_id,
                            razorpay_order_id: rzpResponse.razorpay_order_id,
                            razorpay_signature: rzpResponse.razorpay_signature,
                            amount: amount,
                            customer_id: customerId,
                            device_id: deviceId,
                            location: location || null
                        })
                    });
                    const verifyData = await verifyRes.json();
                    if (!verifyRes.ok) {
                        throw new Error(verifyData.detail || "Verification failed.");
                    }
                    const decision = verifyData.decision?.decision || verifyData.recommendation || "ALLOW";
                    status.innerText =
                        `Investigated (${verifyData.transaction_id}): Score ${verifyData.risk_score} (${verifyData.risk_level}) — Decision: ${decision}`;
                } catch (err) {
                    console.error(err);
                    status.innerText = "Payment completed, but verification failed: " + err.message;
                }
            },
            prefill: { email: customerId },
            theme: { color: "#111827" }
        };

        const razorpay = new Razorpay(options);

        razorpay.on("payment.failed", async function (failResponse) {
            console.log("Payment failed:", failResponse.error);
            status.innerText = "Recording failed payment & running risk investigation...";
            try {
                const metadata = failResponse.error?.metadata || {};
                const failRes = await fetch("/payments/record-failure", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        payment_id: metadata.payment_id || null,
                        order_id: metadata.order_id || data.order_id,
                        amount: amount,
                        customer_id: customerId,
                        device_id: deviceId,
                        location: location || null,
                        error_reason: failResponse.error?.reason || null,
                        error_description: failResponse.error?.description || null
                    })
                });
                const failData = await failRes.json();
                if (failRes.ok) {
                    const decision = failData.decision?.decision || "REVIEW";
                    status.innerText =
                        `Failure recorded (${failData.transaction_id}): Score ${failData.risk_score} (${failData.risk_level}) — Decision: ${decision}`;
                } else {
                    status.innerText = "Payment failed. Could not record failure.";
                }
            } catch (err) {
                console.error(err);
                status.innerText = "Payment failed: " + (failResponse.error?.description || err.message);
            }
        });

        razorpay.open();
    } catch (error) {
        console.error(error);
        status.innerText = "Error: " + error.message;
    }
}
