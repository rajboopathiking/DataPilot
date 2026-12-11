
import pydataui as pdu


# ==========================================
# 1. CLIENT-SIDE SHOPPING STORE
# ==========================================

StoreApp = pdu.from_jsx("""
<div
    x-data="{
        products: [
            {
                id: 1,
                name: 'MacBook Air M3',
                price: 999.00,
                description: 'Apple laptop'
            },
            {
                id: 2,
                name: 'iPhone 16',
                price: 799.00,
                description: 'Apple smartphone'
            },
            {
                id: 3,
                name: 'AirPods Pro',
                price: 249.00,
                description: 'Wireless earbuds'
            }
        ],

        cart: [],

        addToCart(product) {
            const existing = this.cart.find(
                item => item.product_id === product.id
            );

            if (existing) {
                existing.quantity++;
            } else {
                this.cart.push({
                    product_id: product.id,
                    name: product.name,
                    price: product.price,
                    quantity: 1
                });
            }
        },

        increase(item) {
            item.quantity++;
        },

        decrease(item) {
            if (item.quantity > 1) {
                item.quantity--;
            } else {
                this.removeItem(item.product_id);
            }
        },

        removeItem(productId) {
            this.cart = this.cart.filter(
                item => item.product_id !== productId
            );
        },

        clearCart() {
            this.cart = [];
        },

        get totalItems() {
            return this.cart.reduce(
                (total, item) => total + item.quantity,
                0
            );
        },

        get totalAmount() {
            return this.cart.reduce(
                (total, item) => total + item.price * item.quantity,
                0
            );
        }
    }"
    class="space-y-8"
>

    <!-- ================================== -->
    <!-- PRODUCT LIST -->
    <!-- ================================== -->

    <section class="space-y-4">

        <h2 class="text-xl font-bold">
            Available Products
        </h2>

        <div class="grid grid-cols-1 md:grid-cols-3 gap-4">

            <template x-for="product in products"
                      x-bind:key="product.id">

                <div class="border rounded-xl p-5 space-y-3">

                    <h3 class="font-semibold text-lg"
                        x-text="product.name">
                    </h3>

                    <p class="text-sm text-gray-500"
                       x-text="product.description">
                    </p>

                    <p class="font-bold text-lg"
                       x-text="'$' + product.price.toFixed(2)">
                    </p>

                    <button
                        type="button"
                        class="w-full bg-blue-600 text-white rounded-lg px-4 py-2 hover:bg-blue-700"
                        x-on:click="addToCart(product)"
                    >
                        Add to Cart
                    </button>

                </div>

            </template>

        </div>

    </section>


    <!-- ================================== -->
    <!-- SHOPPING CART -->
    <!-- ================================== -->

    <section class="space-y-4">

        <div class="flex justify-between items-center">

            <h2 class="text-xl font-bold">
                Shopping Cart
            </h2>

            <span
                class="bg-blue-100 text-blue-700 px-3 py-1 rounded-full text-sm"
                x-text="totalItems + ' items'"
            >
            </span>

        </div>


        <!-- EMPTY CART -->

        <div
            x-show="cart.length === 0"
            class="border rounded-xl p-8 text-center text-gray-500"
        >
            Your cart is empty.
        </div>


        <!-- CART ITEMS -->

        <div class="space-y-3">

            <template x-for="item in cart"
                      x-bind:key="item.product_id">

                <div class="border rounded-xl p-4 flex flex-wrap justify-between items-center gap-4">

                    <!-- PRODUCT DETAILS -->

                    <div class="space-y-1">

                        <h3 class="font-semibold"
                            x-text="item.name">
                        </h3>

                        <p class="text-sm text-gray-500"
                           x-text="'$' + item.price.toFixed(2) + ' each'">
                        </p>

                        <p class="font-medium"
                           x-text="'Subtotal: $' + (item.price * item.quantity).toFixed(2)">
                        </p>

                    </div>


                    <!-- QUANTITY CONTROLS -->

                    <div class="flex items-center gap-2">

                        <button
                            type="button"
                            class="border rounded-lg px-3 py-1"
                            x-on:click="decrease(item)"
                        >
                            -
                        </button>

                        <span class="font-semibold"
                              x-text="item.quantity">
                        </span>

                        <button
                            type="button"
                            class="border rounded-lg px-3 py-1"
                            x-on:click="increase(item)"
                        >
                            +
                        </button>

                        <button
                            type="button"
                            class="text-red-600 border border-red-200 rounded-lg px-3 py-1"
                            x-on:click="removeItem(item.product_id)"
                        >
                            Remove
                        </button>

                    </div>

                </div>

            </template>

        </div>

    </section>


    <!-- ================================== -->
    <!-- ORDER SUMMARY -->
    <!-- ================================== -->

    <section class="border rounded-xl p-5 space-y-4">

        <h2 class="text-xl font-bold">
            Order Summary
        </h2>

        <div class="flex justify-between">

            <span>Total Items</span>

            <strong x-text="totalItems"></strong>

        </div>

        <div class="flex justify-between text-lg">

            <span>Total Amount</span>

            <strong x-text="'$' + totalAmount.toFixed(2)">
            </strong>

        </div>

        <button
            type="button"
            class="w-full bg-red-600 text-white rounded-lg px-4 py-3 disabled:opacity-50 disabled:cursor-not-allowed"
            x-on:click="clearCart()"
            x-bind:disabled="cart.length === 0"
        >
            Clear Cart
        </button>

    </section>

</div>
""")


# ==========================================
# 2. PAGE
# ==========================================

@pdu.page("/")
def products_page():

    pdu.title("DataPilot - Product Store")

    pdu.text(
        "Client-side shopping cart demonstration"
    )

    pdu.divider()

    # Render custom JSX component
    pdu.write(StoreApp())


# ==========================================
# 3. APPLICATION
# ==========================================

if __name__ == "__main__":
    pdu.run(port=8000)