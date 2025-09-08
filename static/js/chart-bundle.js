/**
 * Chart.js bundle for Trending Topics
 * This file includes the Chart.js library and custom initialization code
 */

// Import Chart.js from node_modules
import Chart from 'chart.js/auto';

// Make Chart globally available
window.Chart = Chart;

// Initialize function for trend charts on dashboard
window.createTrendChart = function(index, history) {
    // Convert history object into an array and filter out null values
    const historyData = Object.entries(history)
        .filter(([_, value]) => value !== null)
        .map(([key, value]) => ({
            year: key.substring(0, 4),
            month: key.substring(4, 6),
            search_volume: value
        }));

    // Sort data by date
    const sortedData = historyData.sort((a, b) => {
        const aDate = new Date(`${a.year}-${a.month}-01`);
        const bDate = new Date(`${b.year}-${b.month}-01`);
        return aDate - bDate;
    });

    // Extract labels and data points
    const labels = sortedData.map(item => {
        const monthNames = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
        return `${monthNames[parseInt(item.month) - 1]} ${item.year}`;
    });

    const dataPoints = sortedData.map(item => item.search_volume);

    // Create the chart
    const ctx = document.getElementById(`trendChart${index}`).getContext('2d');
    new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Search Volume',
                data: dataPoints,
                fill: true,
                backgroundColor: 'rgba(59, 130, 246, 0.15)',
                borderColor: 'rgb(59, 130, 246)',
                borderWidth: 2,
                tension: 0.4,
                pointRadius: 0,
                pointHoverRadius: 0
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            layout: {
                padding: { left: 5, right: 5, top: 5, bottom: 5 }
            },
            scales: {
                y: {
                    beginAtZero: false,
                    grid: { display: true, color: 'rgba(226, 232, 240, 0.6)', drawBorder: false },
                    ticks: { display: false },
                    border: { display: false }
                },
                x: {
                    grid: { display: false },
                    ticks: { display: false },
                    border: { display: false }
                }
            },
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: 'rgba(15, 23, 42, 0.9)',
                    padding: 12,
                    titleColor: '#fff',
                    bodyColor: '#fff',
                    titleFont: { size: 13, weight: 'bold' },
                    bodyFont: { size: 13 },
                    cornerRadius: 6,
                    displayColors: false,
                    callbacks: {
                        title: function(context) {
                            return context[0].label;
                        },
                        label: function(context) {
                            return `Search Volume: ${context.parsed.y.toLocaleString()}`;
                        }
                    }
                }
            }
        }
    });
};

// Initialize function for volume trend chart on details page
window.createVolumeTrendChart = function(monthlySearches) {
    let labels = [], dataPoints = [];
    for (let k in monthlySearches) {
        if (monthlySearches[k] !== null) {
            labels.push(k);
            dataPoints.push(monthlySearches[k]);
        }
    }
    const ctx = document.getElementById('volumeTrendChart').getContext('2d');
    new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Monthly Search Volume',
                data: dataPoints,
                fill: true,
                backgroundColor: 'rgba(59, 130, 246, 0.1)',
                borderColor: 'rgb(59, 130, 246)',
                tension: 0.3,
                pointRadius: 0,
                pointHoverRadius: 0
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: { beginAtZero: false },
                x: { grid: { display: false } }
            },
            plugins: { legend: { display: false } }
        }
    });
};