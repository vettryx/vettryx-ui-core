(() => {
    for (const input of document.querySelectorAll('input[type="file"]:not([hidden])')) {
        if (input.closest('.vx-file')) continue;

        const wrapper = document.createElement('span');
        wrapper.className = 'vx-file';
        const button = document.createElement('span');
        button.className = 'vx-btn vx-btn--secondary';
        button.textContent = 'Selecionar arquivo';
        const status = document.createElement('span');
        status.className = 'vx-file-name';
        input.after(wrapper);
        wrapper.append(button, status);
        button.setAttribute('aria-hidden', 'true');
        status.setAttribute('aria-hidden', 'true');
        wrapper.append(input);

        const update = () => {
            status.textContent = Array.from(input.files, file => file.name).join(', ')
                || 'Nenhum arquivo selecionado';
        };
        input.addEventListener('change', update);
        input.form?.addEventListener('reset', () => setTimeout(update, 0));
        update();
    }
})();
