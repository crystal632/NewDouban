document.addEventListener("DOMContentLoaded", () => {
    const posters = [
        ["霸王别姬", "1291546"],
        ["千与千寻", "1291561"],
        ["肖申克的救赎", "1292052"],
        ["泰坦尼克号", "1292722"]
    ];

    document.querySelectorAll(".poster").forEach(poster => {
        const title = poster.textContent.trim();
        const match = posters.find(
            item => title.includes(item[0])
        );

        if (!match) return;

        const img = new Image();
        img.alt = match[0] + "电影海报";
        img.loading = "lazy";

        img.onload = () => {
            poster.replaceChildren(img);
            poster.classList.add("has-poster");
        };

        img.src = `/static/posters/${match[1]}.jpg`;
    });

    document.querySelectorAll(
        'select[name="rating"]'
    ).forEach(select => {
        const values = [...select.options].map(
            option => option.value
        );

        if (![1,2,3,4,5].every(
            n => values.includes(String(n))
        )) return;

        const stars = document.createElement("div");
        stars.className = "interactive-stars";
        stars.setAttribute("role", "group");
        stars.setAttribute("aria-label", "电影评分");

        const label = document.createElement("span");
        label.className = "star-label";
        label.setAttribute("aria-live", "polite");

        const buttons = [];

        function paint(value) {
            buttons.forEach((button, index) => {
                button.classList.toggle(
                    "selected", index < value
                );
                button.setAttribute(
                    "aria-pressed",
                    String(index + 1 === Number(select.value))
                );
            });

            label.textContent = value
                ? `${value} / 5 星`
                : "请选择评分";
        }

        for (let n = 1; n <= 5; n++) {
            const button = document.createElement("button");
            button.type = "button";
            button.textContent = "★";
            button.setAttribute("aria-label", `${n} 星`);

            button.addEventListener("click", () => {
                select.value = String(n);
                select.dispatchEvent(
                    new Event("change", {bubbles: true})
                );
                paint(n);
            });

            button.addEventListener(
                "mouseenter", () => paint(n)
            );

            buttons.push(button);
            stars.appendChild(button);
        }

        stars.appendChild(label);
        stars.addEventListener(
            "mouseleave", () => paint(Number(select.value))
        );

        select.after(stars);
        select.classList.add("native-rating");
        paint(Number(select.value));
    });

    document.querySelectorAll("nav a").forEach(link => {
        if (link.getAttribute("href") === location.pathname) {
            link.classList.add("nav-active");
        }
    });
});
