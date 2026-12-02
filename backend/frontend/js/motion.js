/**
 * HireSphere — Lenis Smooth Scrolling + Disciplined GSAP Scroll Animations + Mobile Nav
 */
(function (global) {
  function initMotionEngine() {
    const prefersReduced =
      global.matchMedia && global.matchMedia("(prefers-reduced-motion: reduce)").matches;

    const progressBar = document.getElementById("scrollProgressBar");
    let lenisInstance = null;

    // 1. Lenis Smooth Scrolling
    if (!prefersReduced && typeof global.Lenis === "function") {
      lenisInstance = new global.Lenis({
        duration: 1.15,
        easing: (t) => Math.min(1, 1.001 - Math.pow(2, -10 * t)),
        orientation: "vertical",
        gestureOrientation: "vertical",
        smoothWheel: true,
        wheelMultiplier: 0.95,
        touchMultiplier: 1.5,
      });

      global.hireSphereLenis = lenisInstance;

      lenisInstance.on("scroll", ({ progress }) => {
        global.__hsScrollProgress = progress || 0;
        if (progressBar) {
          progressBar.style.transform = `scaleX(${Math.min(1, Math.max(0, progress || 0))})`;
        }
        if (global.ScrollTrigger) {
          global.ScrollTrigger.update();
        }
      });

      if (global.gsap) {
        global.gsap.ticker.add((time) => {
          lenisInstance.raf(time * 1000);
        });
        global.gsap.ticker.lagSmoothing(0);
      } else {
        const raf = (time) => {
          lenisInstance.raf(time);
          global.requestAnimationFrame(raf);
        };
        global.requestAnimationFrame(raf);
      }
    } else {
      global.addEventListener(
        "scroll",
        () => {
          const maxScroll = Math.max(
            1,
            document.documentElement.scrollHeight - global.innerHeight
          );
          const progress = global.scrollY / maxScroll;
          global.__hsScrollProgress = progress;
          if (progressBar) {
            progressBar.style.transform = `scaleX(${Math.min(1, Math.max(0, progress))})`;
          }
        },
        { passive: true }
      );
    }

    // 2. Mobile Landing Nav Drawer
    const mobileToggle = document.getElementById("landingMenuToggle");
    const mobileDrawer = document.getElementById("landingMobileMenu");
    if (mobileToggle && mobileDrawer) {
      mobileToggle.addEventListener("click", () => {
        const isOpen = mobileDrawer.classList.toggle("open");
        mobileToggle.setAttribute("aria-expanded", String(isOpen));
      });
      mobileDrawer.querySelectorAll("a").forEach((link) => {
        link.addEventListener("click", () => {
          mobileDrawer.classList.remove("open");
          mobileToggle.setAttribute("aria-expanded", "false");
        });
      });
    }

    // Smooth anchor navigation via Lenis
    document.querySelectorAll('a[href^="#"]').forEach((anchor) => {
      anchor.addEventListener("click", (e) => {
        const href = anchor.getAttribute("href");
        if (!href || href === "#") return;
        const target = document.querySelector(href);
        if (!target) return;
        e.preventDefault();
        if (lenisInstance) {
          lenisInstance.scrollTo(target, { offset: -74 });
        } else {
          target.scrollIntoView({ behavior: "smooth", block: "start" });
        }
      });
    });

    // Sticky Nav Scroll State
    const nav = document.querySelector(".landing-nav");
    if (nav) {
      const updateNav = () => {
        if (global.scrollY > 20) {
          nav.classList.add("scrolled");
        } else {
          nav.classList.remove("scrolled");
        }
      };
      global.addEventListener("scroll", updateNav, { passive: true });
      updateNav();
    }

    // 3. Clean GSAP Entrance & ScrollTrigger Reveals (no wobbly tilt)
    if (!prefersReduced && global.gsap) {
      const gsap = global.gsap;
      if (global.ScrollTrigger) {
        gsap.registerPlugin(global.ScrollTrigger);
      }

      const heroItems = document.querySelectorAll(".hero-stagger");
      if (heroItems.length) {
        gsap.from(heroItems, {
          y: 26,
          opacity: 0,
          duration: 0.8,
          stagger: 0.09,
          ease: "power3.out",
          clearProps: "transform",
        });
      }

      const heroPreview = document.querySelector(".preview-window");
      if (heroPreview) {
        gsap.from(heroPreview, {
          y: 30,
          opacity: 0,
          duration: 0.9,
          delay: 0.16,
          ease: "power3.out",
          clearProps: "transform",
        });
      }

      if (global.ScrollTrigger) {
        document.querySelectorAll("[data-reveal-group]").forEach((group) => {
          const cards = group.querySelectorAll("[data-reveal-item]");
          if (!cards.length) return;
          gsap.from(cards, {
            scrollTrigger: {
              trigger: group,
              start: "top 85%",
              once: true,
            },
            y: 28,
            opacity: 0,
            duration: 0.65,
            stagger: 0.07,
            ease: "power2.out",
            clearProps: "transform",
          });
        });

        document.querySelectorAll(".section-head").forEach((head) => {
          gsap.from(head, {
            scrollTrigger: {
              trigger: head,
              start: "top 88%",
              once: true,
            },
            y: 22,
            opacity: 0,
            duration: 0.65,
            ease: "power2.out",
            clearProps: "transform",
          });
        });
      }

      const kpiCards = document.querySelectorAll(".kpi-card");
      if (kpiCards.length) {
        gsap.from(kpiCards, {
          y: 16,
          opacity: 0,
          duration: 0.48,
          stagger: 0.06,
          ease: "power2.out",
          clearProps: "transform",
        });
      }
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initMotionEngine);
  } else {
    initMotionEngine();
  }
})(window);
