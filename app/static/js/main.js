// ============================================================
// MAIN JAVASCRIPT: SISTEM ANALISIS SENTIMEN UNINDRA
// ============================================================

document.addEventListener('DOMContentLoaded', function () {
  // 1. Sidebar Toggle
  const toggleBtn = document.getElementById('sidebarToggle');
  const sidebar = document.getElementById('sidebar');
  const mainWrapper = document.getElementById('main-wrapper');

  if (toggleBtn && sidebar && mainWrapper) {
    toggleBtn.addEventListener('click', function () {
      sidebar.classList.toggle('collapsed');
      mainWrapper.classList.toggle('expanded');
    });
  }

  // 2. Initialize Bootstrap Tooltips
  const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
  tooltipTriggerList.map(function (tooltipTriggerEl) {
    return new bootstrap.Tooltip(tooltipTriggerEl);
  });
});

// Helper Fungsi Polling Background Task
function pollTaskStatus(taskId, onProgress, onComplete, onError) {
  const interval = setInterval(async () => {
    try {
      const response = await fetch(`/api/task-status/${taskId}`);
      const data = await response.json();

      if (onProgress) {
        onProgress(data);
      }

      if (data.status === 'completed') {
        clearInterval(interval);
        if (onComplete) onComplete(data);
      } else if (data.status === 'error') {
        clearInterval(interval);
        if (onError) onError(data);
      }
    } catch (err) {
      clearInterval(interval);
      if (onError) onError({ message: 'Terjadi kendala koneksi ke server.' });
    }
  }, 1000);
}
