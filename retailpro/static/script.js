document.addEventListener("DOMContentLoaded", () => {
    const uploadForm = document.getElementById("uploadForm");
    const overlay = document.getElementById("loadingOverlay");

    if (uploadForm && overlay) {
        uploadForm.addEventListener("submit", () => {
            overlay.classList.add("active");
            overlay.setAttribute("aria-hidden", "false");
        });
    }

    if (!window.dashboardData) {
        return;
    }

    const topProducts = window.dashboardData.topProducts || [];
    const allRules = window.dashboardData.allRules || [];

    renderTopProductsChart(topProducts);
    renderRulesScatterChart(allRules);
});

function renderTopProductsChart(products) {
    const chartElement = document.getElementById("topProductsChart");
    if (!chartElement || !products.length) {
        return;
    }

    new Chart(chartElement, {
        type: "bar",
        data: {
            labels: products.map((item) => item.Product),
            datasets: [
                {
                    label: "Purchase Count",
                    data: products.map((item) => item.PurchaseCount),
                    backgroundColor: [
                        "#ee6c4d",
                        "#f18f6f",
                        "#f3a683",
                        "#24476d",
                        "#42688f",
                        "#6d8dad",
                        "#14213d",
                        "#d87352",
                        "#f0b69e",
                        "#3d5a80"
                    ],
                    borderRadius: 10
                }
            ]
        },
        options: {
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false }
            },
            scales: {
                x: {
                    ticks: {
                        color: "#5b6478"
                    }
                },
                y: {
                    beginAtZero: true,
                    ticks: {
                        color: "#5b6478"
                    }
                }
            }
        }
    });
}

function renderRulesScatterChart(rules) {
    const chartElement = document.getElementById("rulesScatterChart");
    if (!chartElement || !rules.length) {
        return;
    }

    new Chart(chartElement, {
        type: "scatter",
        data: {
            datasets: [
                {
                    label: "Association Rules",
                    data: rules.map((rule) => ({
                        x: rule.support,
                        y: rule.confidence,
                        lift: rule.lift,
                        pair: `${rule.antecedents} -> ${rule.consequents}`
                    })),
                    backgroundColor: "rgba(36, 71, 109, 0.75)",
                    pointRadius: rules.map((rule) => Math.max(5, rule.lift * 2.5))
                }
            ]
        },
        options: {
            maintainAspectRatio: false,
            plugins: {
                tooltip: {
                    callbacks: {
                        label(context) {
                            const point = context.raw;
                            return `${point.pair} | support ${point.x.toFixed(3)}, confidence ${point.y.toFixed(3)}, lift ${point.lift.toFixed(3)}`;
                        }
                    }
                }
            },
            scales: {
                x: {
                    title: {
                        display: true,
                        text: "Support"
                    },
                    ticks: {
                        color: "#5b6478"
                    }
                },
                y: {
                    title: {
                        display: true,
                        text: "Confidence"
                    },
                    ticks: {
                        color: "#5b6478"
                    }
                }
            }
        }
    });
}
