import { initInsurance3D } from '/static/js/insurance3d.js';

const themeToggle = document.getElementById('themeToggle');
themeToggle.addEventListener('click', () => {
  const html = document.documentElement;
  const next = html.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
  html.setAttribute('data-theme', next);
  themeToggle.textContent = next === 'dark' ? '☀ Light' : '🌙 Dark';
});

let view3d = null;

async function calculateQuote() {
  const payload = {
    age: Number(document.getElementById('inAge').value),
    sex: document.getElementById('inSex').value,
    bmi: Number(document.getElementById('inBmi').value),
    children: Number(document.getElementById('inChildren').value),
    smoker: document.getElementById('inSmoker').value,
    region: document.getElementById('inRegion').value,
  };

  const res = await fetch('/api/quote', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  const data = await res.json();

  document.getElementById('kpiAnnual').textContent = `$${data.annual_charges.toLocaleString()}`;
  document.getElementById('kpiMonthly').textContent = `Monthly: $${data.monthly_premium.toLocaleString()} · Band: $${data.band_low.toLocaleString()}–$${data.band_high.toLocaleString()}`;

  const totalSave = data.quit_smoking_savings + data.healthy_bmi_savings;
  if (totalSave > 0) {
    document.getElementById('kpiSavings').textContent = `Save $${Math.round(totalSave).toLocaleString()}/yr`;
    const parts = [];
    if (data.quit_smoking_savings > 0) parts.push(`Quit smoking: -$${Math.round(data.quit_smoking_savings).toLocaleString()}`);
    if (data.healthy_bmi_savings > 0) parts.push(`BMI 24.5: -$${Math.round(data.healthy_bmi_savings).toLocaleString()}`);
    document.getElementById('kpiSavingsNote').textContent = parts.join(' · ');
  } else {
    document.getElementById('kpiSavings').textContent = 'Optimal Risk Tier';
    document.getElementById('kpiSavingsNote').textContent = 'Non-smoker with healthy BMI';
  }

  if (view3d) {
    view3d.updateQuoteBeacon(payload.age, payload.bmi, data.annual_charges);
  }
}

document.getElementById('quoteForm').addEventListener('submit', (e) => {
  e.preventDefault();
  calculateQuote();
});

async function bootstrap() {
  const metrics = await (await fetch('/api/metrics')).json();

  view3d = initInsurance3D({
    canvas: document.getElementById('ins3dCanvas'),
    fallback: document.getElementById('ins3dFallback'),
    points: metrics.points_3d,
  });

  new Chart(document.getElementById('bmiBandChart'), {
    type: 'bar',
    data: {
      labels: metrics.bmi_band_stats.map((b) => b.band),
      datasets: [
        {
          label: 'Smoker Avg ($)',
          data: metrics.bmi_band_stats.map((b) => b.smoker_avg),
          backgroundColor: 'rgba(244, 63, 94, 0.78)',
          borderRadius: 6,
        },
        {
          label: 'Non-Smoker Avg ($)',
          data: metrics.bmi_band_stats.map((b) => b.nonsmoker_avg),
          backgroundColor: 'rgba(16, 185, 129, 0.78)',
          borderRadius: 6,
        },
      ],
    },
    options: {
      responsive: true,
      plugins: { legend: { labels: { color: '#949eb3' } } },
      scales: {
        x: { ticks: { color: '#949eb3' }, grid: { display: false } },
        y: { ticks: { color: '#949eb3' }, grid: { color: 'rgba(255,255,255,0.07)' } },
      },
    },
  });

  new Chart(document.getElementById('regionChart'), {
    type: 'bar',
    data: {
      labels: metrics.regional_stats.map((r) => r.region),
      datasets: [
        {
          label: 'Regional Mean Annual Charge ($)',
          data: metrics.regional_stats.map((r) => r.avg_charges),
          backgroundColor: 'rgba(99, 102, 241, 0.75)',
          borderRadius: 6,
        },
      ],
    },
    options: {
      responsive: true,
      plugins: { legend: { labels: { color: '#949eb3' } } },
      scales: {
        x: { ticks: { color: '#949eb3' }, grid: { display: false } },
        y: { ticks: { color: '#949eb3' }, grid: { color: 'rgba(255,255,255,0.07)' } },
      },
    },
  });

  await calculateQuote();
}

bootstrap();
