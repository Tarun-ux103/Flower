const recipientInput = document.getElementById("recipient-name");
const copyButton = document.getElementById("copy-gift-link");
const shareStatus = document.getElementById("share-status");

const params = new URLSearchParams(window.location.search);
const recipientFromLink = params.get("to");
if (recipientFromLink) {
  recipientInput.value = recipientFromLink;
}

function updateRecipient() {
  shareStatus.textContent = "";
}

recipientInput.addEventListener("input", updateRecipient);
updateRecipient();

copyButton.addEventListener("click", async () => {
  const giftUrl = new URL(window.location.href);
  const recipient = recipientInput.value.trim();
  giftUrl.searchParams.delete("shadow");
  giftUrl.searchParams.delete("rose");
  giftUrl.searchParams.delete("gift");
  if (recipient) {
    giftUrl.searchParams.set("to", recipient);
  } else {
    giftUrl.searchParams.delete("to");
  }

  try {
    await navigator.clipboard.writeText(giftUrl.toString());
    shareStatus.textContent = recipient ? `Gift link copied for ${recipient}.` : "Gift link copied.";
  } catch {
    shareStatus.textContent = giftUrl.toString();
  }
});