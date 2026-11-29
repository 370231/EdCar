(function () {
  "use strict";

  document.addEventListener("DOMContentLoaded", function () {
    // 手機選單
    var toggle = document.getElementById("navToggle");
    var nav = document.getElementById("mainNav");
    if (toggle && nav) {
      toggle.addEventListener("click", function () {
        var open = nav.classList.toggle("open");
        toggle.setAttribute("aria-expanded", open ? "true" : "false");
      });
    }

    // 圖片畫廊
    var main = document.getElementById("galleryMain");
    var thumbs = document.querySelectorAll(".thumb");
    if (main && thumbs.length) {
      thumbs.forEach(function (thumb) {
        thumb.addEventListener("click", function () {
          var src = thumb.getAttribute("data-src");
          if (!src) return;
          main.src = src;
          thumbs.forEach(function (item) {
            item.classList.remove("active");
          });
          thumb.classList.add("active");
        });
      });
    }

    // 刪除確認
    document.querySelectorAll("form[data-confirm]").forEach(function (form) {
      form.addEventListener("submit", function (event) {
        if (!window.confirm(form.getAttribute("data-confirm"))) {
          event.preventDefault();
        }
      });
    });

    // 提示訊息自動消失
    document.querySelectorAll(".flash").forEach(function (flash) {
      window.setTimeout(function () {
        flash.classList.add("fade-out");
        window.setTimeout(function () {
          flash.remove();
        }, 420);
      }, 4500);
    });
  });
})();
