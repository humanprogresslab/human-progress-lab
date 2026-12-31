/* Move focus to the sent-for-review card after a note is submitted. */
(function () {
  "use strict";
  function focusCard() {
    var card = document.getElementById("sent");
    if (card) card.focus({ preventScroll: true });
  }
  if (document.readyState === "complete") focusCard();
  else window.addEventListener("load", focusCard);
})();
