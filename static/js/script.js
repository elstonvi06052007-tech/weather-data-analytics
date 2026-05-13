/**
 * Weather Data Analytics — front-end interactions
 * Scroll reveals, animated counters, navbar state, form validation.
 */

(function () {
  "use strict";

  /**
   * Navbar: add scrolled class for glass background after offset.
   */
  function initNavbarScroll() {
    const nav = document.querySelector(".main-navbar");
    if (!nav) return;

    const threshold = 24;
    function onScroll() {
      if (window.scrollY > threshold) {
        nav.classList.add("navbar-scrolled");
      } else {
        nav.classList.remove("navbar-scrolled");
      }
    }

    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
  }

  /**
   * IntersectionObserver: fade/slide elements when they enter viewport.
   */
  function initScrollReveal() {
    const elements = document.querySelectorAll(".reveal");
    if (!elements.length) return;

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("reveal-visible");
            observer.unobserve(entry.target);
          }
        });
      },
      { root: null, rootMargin: "0px 0px -8% 0px", threshold: 0.08 }
    );

    elements.forEach((el) => observer.observe(el));
  }

  /**
   * Animate numeric counters from data-target to final value.
   */
  function initCounters() {
    const counters = document.querySelectorAll(".counter[data-target]");
    if (!counters.length) return;

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          const el = entry.target;
          const target = parseFloat(el.getAttribute("data-target"));
          const suffix = el.getAttribute("data-suffix") || "";
          const duration = 1600;
          const start = performance.now();

          function tick(now) {
            const p = Math.min((now - start) / duration, 1);
            const eased = 1 - Math.pow(1 - p, 3);
            const current = Math.round(target * eased * 10) / 10;
            el.textContent = Number.isInteger(target) ? Math.round(current) : current.toFixed(1);
            el.textContent += suffix;
            if (p < 1) requestAnimationFrame(tick);
          }

          requestAnimationFrame(tick);
          observer.unobserve(el);
        });
      },
      { threshold: 0.4 }
    );

    counters.forEach((c) => observer.observe(c));
  }

  /**
   * Hero rain: spawn vertical lines at random horizontal positions.
   */
  function initHeroRain() {
    const container = document.querySelector(".hero-rain");
    if (!container) return;

    const count = 48;
    for (let i = 0; i < count; i++) {
      const drop = document.createElement("span");
      drop.style.left = `${Math.random() * 100}%`;
      drop.style.animationDuration = `${0.8 + Math.random() * 0.8}s`;
      drop.style.animationDelay = `${Math.random() * 2}s`;
      drop.style.opacity = `${0.15 + Math.random() * 0.25}`;
      container.appendChild(drop);
    }
  }

  /**
   * Bar chart: animate bar heights from data-height (0–100).
   */
  function initBarCharts() {
    document.querySelectorAll(".bar-chart").forEach((chart) => {
      const bars = chart.querySelectorAll(".bar-chart__bar[data-height]");
      const run = () => {
        bars.forEach((bar) => {
          const h = bar.getAttribute("data-height");
          bar.style.height = `${h}%`;
        });
      };
      const io = new IntersectionObserver(
        (entries) => {
          entries.forEach((e) => {
            if (e.isIntersecting) {
              run();
              io.disconnect();
            }
          });
        },
        { threshold: 0.2 }
      );
      io.observe(chart);
    });
  }

  /**
   * Dashboard mobile sidebar toggle.
   */
  function initSidebarToggle() {
    const btn = document.querySelector("[data-sidebar-toggle]");
    const sidebar = document.querySelector(".dashboard-sidebar");
    if (!btn || !sidebar) return;

    btn.addEventListener("click", () => {
      sidebar.classList.toggle("sidebar-open");
    });

    document.addEventListener("click", (e) => {
      if (window.innerWidth > 991) return;
      if (!sidebar.classList.contains("sidebar-open")) return;
      if (sidebar.contains(e.target) || btn.contains(e.target)) return;
      sidebar.classList.remove("sidebar-open");
    });
  }

  /**
   * Signup form: client-side validation (demo; no server persistence).
   */
  function initSignupValidation() {
    const form = document.getElementById("signupForm");
    if (!form) return;

    const username = document.getElementById("signupUsername");
    const email = document.getElementById("signupEmail");
    const password = document.getElementById("signupPassword");
    const confirm = document.getElementById("signupConfirm");

    form.addEventListener("submit", (e) => {
      e.preventDefault();
      let valid = true;

      function setInvalid(field, message) {
        valid = false;
        field.setCustomValidity(message);
        field.reportValidity();
      }

      [username, email, password, confirm].forEach((f) => f && f.setCustomValidity(""));

      if (username && username.value.trim().length < 3) {
        setInvalid(username, "Username must be at least 3 characters.");
        return;
      }

      if (email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.value.trim())) {
        setInvalid(email, "Enter a valid email address.");
        return;
      }

      if (password && password.value.length < 8) {
        setInvalid(password, "Password must be at least 8 characters.");
        return;
      }

      if (password && confirm && password.value !== confirm.value) {
        setInvalid(confirm, "Passwords do not match.");
        return;
      }

      if (valid) {
        alert("Demo only: registration is not persisted. You can proceed to Login.");
        form.reset();
      }
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    initNavbarScroll();
    initScrollReveal();
    initCounters();
    initHeroRain();
    initBarCharts();
    initSidebarToggle();
    initSignupValidation();
  });
})();
