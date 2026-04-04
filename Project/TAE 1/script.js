document.addEventListener("DOMContentLoaded", () => {
  const canvas = document.getElementById("performanceChart");
  if (!canvas) return;

  const ctx = canvas.getContext("2d");
  
  // Create beautiful gradient for bars
  const gradient = ctx.createLinearGradient(0, 0, 0, 300);
  gradient.addColorStop(0, "rgba(88, 166, 255, 0.9)");
  gradient.addColorStop(1, "rgba(88, 166, 255, 0.2)");
  
  // Highlight Final Score differently
  const scoreGradient = ctx.createLinearGradient(0, 0, 0, 300);
  scoreGradient.addColorStop(0, "rgba(63, 185, 80, 0.9)");
  scoreGradient.addColorStop(1, "rgba(63, 185, 80, 0.2)");

  const overallData = window.__LAST_RESULT_OVERALL__;
  const singleData = window.__LAST_RESULT__;

  // Render Overall Comparison Chart if overallData exists
  if (overallData) {
    new Chart(ctx, {
      type: "bar",
      data: {
        labels: ["TOC", "AI", "IOT", "EH", "CFI", "Overall (%)"],
        datasets: [
          {
            label: "Score",
            data: [
              overallData.TOC, 
              overallData.AI, 
              overallData.IOT, 
              overallData.EH, 
              overallData.CFI, 
              overallData.percentage
            ],
            backgroundColor: [gradient, gradient, gradient, gradient, gradient, scoreGradient],
            borderColor: ["#58a6ff", "#58a6ff", "#58a6ff", "#58a6ff", "#58a6ff", "#3fb950"],
            borderWidth: 2,
            borderRadius: 6,
          },
        ],
      },
      options: getChartOptions()
    });
  } 
  // Render Single Subject Chart
  else if (singleData) {
    new Chart(ctx, {
      type: "bar",
      data: {
        labels: ["Attendance", "Assignment", "Exam", "Final Score"],
        datasets: [
          {
            label: "Performance (%)",
            data: [singleData.attendance, singleData.assignment, singleData.exam, singleData.score],
            backgroundColor: [gradient, gradient, gradient, scoreGradient],
            borderColor: ["#58a6ff", "#58a6ff", "#58a6ff", "#3fb950"],
            borderWidth: 2,
            borderRadius: 6,
          },
        ],
      },
      options: getChartOptions()
    });
  }
});

function getChartOptions() {
  return {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: { display: false },
      tooltip: {
        backgroundColor: "#161b22",
        titleColor: "#c9d1d9",
        bodyColor: "#c9d1d9",
        borderColor: "#30363d",
        borderWidth: 1,
        padding: 12,
        displayColors: false,
        callbacks: {
          label: function(context) {
            return context.parsed.y + (context.label.includes('%') ? "" : "%");
          }
        }
      }
    },
    scales: {
      y: {
        beginAtZero: true,
        max: 100,
        grid: { color: "rgba(48, 54, 61, 0.5)" },
        ticks: { color: "#8b949e", font: { family: "'Outfit', sans-serif" } }
      },
      x: {
        grid: { display: false },
        ticks: { color: "#c9d1d9", font: { family: "'Outfit', sans-serif", size: 13, weight: 500 } }
      }
    }
  };
}

function setEvaluationMode(mode) {
  const singleForm = document.getElementById("single-eval-form");
  const overallForm = document.getElementById("overall-eval-form");
  const buttons = document.querySelectorAll(".mode-button");

  if (mode === "single") {
    singleForm.classList.remove("hidden");
    overallForm.classList.add("hidden");
  } else {
    singleForm.classList.add("hidden");
    overallForm.classList.remove("hidden");
  }

  buttons.forEach((btn) => {
    if (
      (mode === "single" && btn.textContent.includes("Single")) ||
      (mode === "overall" && btn.textContent.includes("Overall"))
    ) {
      btn.classList.add("active");
      btn.style.background = "linear-gradient(135deg, #3b82f6, #2563eb)";
      btn.style.color = "#fff";
      btn.style.border = "none";
    } else {
      btn.classList.remove("active");
      btn.style.background = "rgba(255, 255, 255, 0.05)";
      btn.style.border = "1px solid rgba(255,255,255,0.1)";
      btn.style.color = "#f3f4f6";
    }
  });
}

