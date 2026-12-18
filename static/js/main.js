
(() => {
    "use strict";

    const navbar = document.getElementById("siteNavbar");
    const progress = document.getElementById("scrollProgress");
    const backTop = document.getElementById("backToTop");

    const navLinks = [
        ...document.querySelectorAll('.navbar .nav-link[href^="#"]')
    ];

    const sections = navLinks
        .map(link => document.querySelector(link.getAttribute("href")))
        .filter(Boolean);

    // NAVBAR DAN SCROLL PROGRESS
    const onScroll = () => {
        const scrollPosition = window.scrollY;

        const maxScroll =
            document.documentElement.scrollHeight -
            window.innerHeight;

        if (navbar) {
            navbar.classList.toggle(
                "scrolled",
                scrollPosition > 35
            );
        }

        if (progress) {
            const percentage = maxScroll > 0
                ? (scrollPosition / maxScroll) * 100
                : 0;

            progress.style.width = percentage + "%";
        }

        if (backTop) {
            backTop.classList.toggle(
                "visible",
                scrollPosition > 500
            );
        }
    };

    window.addEventListener("scroll", onScroll, {
        passive: true
    });

    onScroll();


    // BACK TO TOP
    if (backTop) {
        backTop.addEventListener("click", () => {
            window.scrollTo({
                top: 0,
                behavior: "smooth"
            });
        });
    }


    // REVEAL ANIMATION
    const revealItems = document.querySelectorAll(".reveal");

    if ("IntersectionObserver" in window) {

        const revealObserver = new IntersectionObserver(
            entries => {

                entries.forEach(entry => {

                    if (entry.isIntersecting) {

                        entry.target.classList.add("is-visible");

                        revealObserver.unobserve(entry.target);
                    }

                });

            },
            {
                threshold: 0.12,
                rootMargin: "0px 0px -35px 0px"
            }
        );

        revealItems.forEach(item => {
            revealObserver.observe(item);
        });

    } else {

        revealItems.forEach(item => {
            item.classList.add("is-visible");
        });

    }


    // ACTIVE NAVIGATION
    if ("IntersectionObserver" in window && sections.length) {

        const sectionObserver = new IntersectionObserver(
            entries => {

                entries.forEach(entry => {

                    if (entry.isIntersecting) {

                        navLinks.forEach(link => {

                            const isActive =
                                link.getAttribute("href") ===
                                "#" + entry.target.id;

                            link.classList.toggle(
                                "active",
                                isActive
                            );

                        });

                    }

                });

            },
            {
                rootMargin: "-35% 0px -55% 0px"
            }
        );

        sections.forEach(section => {
            sectionObserver.observe(section);
        });

    }


    // TUTUP NAVBAR MOBILE SETELAH MENU DIPILIH
    navLinks.forEach(link => {

        link.addEventListener("click", () => {

            const menu = document.getElementById("mainNavbar");

            if (
                menu &&
                menu.classList.contains("show") &&
                window.bootstrap
            ) {

                window.bootstrap.Collapse
                    .getOrCreateInstance(menu)
                    .hide();

            }

        });

    });

})();
