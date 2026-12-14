// آدرس Backend؛ اگر پورت یا آدرس FastAPI را عوض کردی، این مقدار را هم تغییر بده.
const API_BASE_URL = "http://127.0.0.1:8000";

const productsTableBody = document.querySelector("#productsTableBody");
const createProductForm = document.querySelector("#createProductForm");
const searchInput = document.querySelector("#searchInput");
const notice = document.querySelector("#notice");
const editDialog = document.querySelector("#editDialog");
const editProductForm = document.querySelector("#editProductForm");
const toast = document.querySelector("#toast");

let products = [];
let productBeingEdited = null;
let toastTimer = null;

function formatNumber(value) {
  return new Intl.NumberFormat("fa-IR", { maximumFractionDigits: 2 }).format(Number(value) || 0);
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function getErrorMessage(data, status) {
  if (data && Array.isArray(data.detail)) {
    return data.detail.map((item) => item.msg || "ورودی نامعتبر است.").join("، ");
  }
  if (data && typeof data.detail === "string") return data.detail;
  if (data && typeof data.message === "string") return data.message;
  return `درخواست با خطای ${status} مواجه شد.`;
}

async function apiRequest(path, options = {}) {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      headers: {
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        ...options.headers,
      },
    });
  } catch (error) {
    throw new Error(
      "ارتباط با Backend برقرار نشد. مطمئن شو FastAPI در حال اجراست و تنظیمات CORS را اضافه کرده‌ای.",
    );
  }

  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json") ? await response.json() : null;

  if (!response.ok) {
    throw new Error(getErrorMessage(data, response.status));
  }
  return data;
}

function showToast(message, isError = false) {
  toast.textContent = message;
  toast.classList.toggle("error", isError);
  toast.classList.add("visible");
  window.clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => toast.classList.remove("visible"), 3300);
}

function showNotice(message, type = "error") {
  notice.textContent = message;
  notice.className = `notice notice-${type}`;
  notice.hidden = false;
}

function clearNotice() {
  notice.hidden = true;
  notice.textContent = "";
}

function updateStats() {
  const totalUnits = products.reduce((sum, product) => sum + Number(product.quantity || 0), 0);
  const totalValue = products.reduce(
    (sum, product) => sum + Number(product.price || 0) * Number(product.quantity || 0),
    0,
  );

  document.querySelector("#productCount").textContent = formatNumber(products.length);
  document.querySelector("#unitCount").textContent = formatNumber(totalUnits);
  document.querySelector("#inventoryValue").textContent = formatNumber(totalValue);
}

function renderProducts() {
  const searchTerm = searchInput.value.trim().toLocaleLowerCase();
  const filteredProducts = products.filter((product) =>
    String(product.name).toLocaleLowerCase().includes(searchTerm),
  );

  document.querySelector("#visibleCount").textContent = `${formatNumber(filteredProducts.length)} محصول`;

  if (filteredProducts.length === 0) {
    const message = products.length === 0
      ? "هنوز محصولی ثبت نکرده‌ای. از فرم افزودن محصول استفاده کن."
      : "محصولی با این نام پیدا نشد.";
    productsTableBody.innerHTML = `<tr><td class="table-message" colspan="5">${message}</td></tr>`;
    return;
  }

  productsTableBody.innerHTML = filteredProducts.map((product) => {
    const id = Number(product.id);
    const price = Number(product.price);
    const quantity = Number(product.quantity);
    const stockValue = price * quantity;

    return `
      <tr>
        <td class="product-cell">
          <strong>${escapeHtml(product.name)}</strong>
          <small>#${id}</small>
        </td>
        <td class="number-cell">${formatNumber(price)}</td>
        <td class="number-cell">${formatNumber(quantity)}</td>
        <td class="number-cell">${formatNumber(stockValue)}</td>
        <td>
          <div class="row-actions">
            <button class="action-button" type="button" data-action="edit" data-id="${id}">ویرایش</button>
            <button class="action-button delete" type="button" data-action="delete" data-id="${id}">حذف</button>
          </div>
        </td>
      </tr>
    `;
  }).join("");
}

async function loadProducts() {
  productsTableBody.innerHTML = '<tr><td class="table-message" colspan="5">در حال دریافت محصولات...</td></tr>';
  clearNotice();

  try {
    const result = await apiRequest("/products");
    if (!Array.isArray(result)) throw new Error("پاسخ Backend در قالب فهرست محصولات نیست.");
    products = result;
    updateStats();
    renderProducts();
  } catch (error) {
    products = [];
    updateStats();
    productsTableBody.innerHTML = '<tr><td class="table-message" colspan="5">دریافت محصولات انجام نشد.</td></tr>';
    showNotice(error.message);
  }
}

createProductForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  const submitButton = createProductForm.querySelector('button[type="submit"]');
  const payload = {
    name: document.querySelector("#productName").value.trim(),
    price: Number(document.querySelector("#productPrice").value),
    quantity: Number(document.querySelector("#productQuantity").value),
  };

  if (!Number.isFinite(payload.price) || !Number.isInteger(payload.quantity)) {
    showToast("قیمت یا تعداد واردشده معتبر نیست.", true);
    return;
  }

  submitButton.disabled = true;
  try {
    await apiRequest("/products", { method: "POST", body: JSON.stringify(payload) });
    createProductForm.reset();
    await loadProducts();
    showToast("محصول با موفقیت اضافه شد.");
  } catch (error) {
    showToast(error.message, true);
  } finally {
    submitButton.disabled = false;
  }
});

productsTableBody.addEventListener("click", async (event) => {
  const button = event.target.closest("button[data-action]");
  if (!button) return;

  const productId = Number(button.dataset.id);
  const selectedProduct = products.find((product) => Number(product.id) === productId);
  if (!selectedProduct) return;

  if (button.dataset.action === "edit") {
    openEditDialog(selectedProduct);
    return;
  }

  if (button.dataset.action === "delete") {
    const confirmed = window.confirm(`محصول «${selectedProduct.name}» حذف شود؟`);
    if (!confirmed) return;

    button.disabled = true;
    try {
      await apiRequest(`/products/${productId}`, { method: "DELETE" });
      await loadProducts();
      showToast("محصول حذف شد.");
    } catch (error) {
      showToast(error.message, true);
      button.disabled = false;
    }
  }
});

function openEditDialog(product) {
  productBeingEdited = product;
  document.querySelector("#editName").value = product.name;
  document.querySelector("#editPrice").value = product.price;
  document.querySelector("#editQuantity").value = product.quantity;
  editDialog.showModal();
}

function closeEditDialog() {
  editDialog.close();
  productBeingEdited = null;
}

document.querySelector("#closeDialogButton").addEventListener("click", closeEditDialog);
document.querySelector("#cancelEditButton").addEventListener("click", closeEditDialog);

editProductForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!productBeingEdited) return;

  const newName = document.querySelector("#editName").value.trim();
  const newPrice = Number(document.querySelector("#editPrice").value);
  const newQuantity = Number(document.querySelector("#editQuantity").value);
  const changes = {};

  if (newName !== productBeingEdited.name) changes.name = newName;
  if (newPrice !== Number(productBeingEdited.price)) changes.price = newPrice;
  if (newQuantity !== Number(productBeingEdited.quantity)) changes.quantity = newQuantity;

  if (Object.keys(changes).length === 0) {
    showToast("هیچ تغییری برای ذخیره وجود نداره.");
    closeEditDialog();
    return;
  }

  const saveButton = editProductForm.querySelector('button[type="submit"]');
  saveButton.disabled = true;
  try {
    await apiRequest(`/products/${productBeingEdited.id}`, {
      method: "PATCH",
      body: JSON.stringify(changes),
    });
    closeEditDialog();
    await loadProducts();
    showToast("تغییرات با موفقیت ذخیره شد.");
  } catch (error) {
    showToast(error.message, true);
  } finally {
    saveButton.disabled = false;
  }
});

searchInput.addEventListener("input", renderProducts);
document.querySelector("#refreshButton").addEventListener("click", loadProducts);

loadProducts();
