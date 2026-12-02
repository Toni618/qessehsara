(function () {
  "use strict";

  // تأیید قبل از حذف (CSP اجازه‌ی onclick درون‌خطی نمی‌دهد)
  document.addEventListener("click", function (e) {
    var el = e.target.closest("[data-confirm]");
    if (el && !window.confirm(el.getAttribute("data-confirm"))) {
      e.preventDefault();
    }
  });

  // جلوگیری از ارسال دوباره‌ی فرم
  document.addEventListener("submit", function (e) {
    var btn = e.target.querySelector("button[type=submit].btn");
    if (btn) {
      setTimeout(function () { btn.disabled = true; }, 0);
    }
  });

  // پنل: تا وقتی قصه‌ای در حال ساخت است، جدول را هر ۴ ثانیه تازه کن
  if (document.body.dataset.busy === "1") {
    var timer = setInterval(function () {
      fetch(window.location.href, { credentials: "same-origin" })
        .then(function (r) { return r.text(); })
        .then(function (html) {
          var doc = new DOMParser().parseFromString(html, "text/html");
          var fresh = doc.getElementById("stories");
          var cur = document.getElementById("stories");
          if (fresh && cur) { cur.innerHTML = fresh.innerHTML; }
          if (doc.body.dataset.busy !== "1") {
            clearInterval(timer);
            document.body.dataset.busy = "0";
          }
        })
        .catch(function () {});
    }, 4000);
  }
})();
