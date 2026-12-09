(function () {
    'use strict';

    const MAX_IMAGE_WIDTH = 1600;
    const WEBP_QUALITY = 0.8;
    const MAX_PDF_BYTES = 25 * 1024 * 1024; // 25 MB

    const formTasks = new WeakMap();

    function formatBytes(bytes) {
        if (!bytes && bytes !== 0) return '';
        if (bytes < 1024) return bytes + ' B';
        if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(0) + ' KB';
        return (bytes / (1024 * 1024)).toFixed(2) + ' MB';
    }

    function getCsrfToken(form) {
        const tokenInput = form ? form.querySelector('input[name="csrfmiddlewaretoken"]') : null;
        if (tokenInput && tokenInput.value) {
            return tokenInput.value;
        }
        const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
        return match ? decodeURIComponent(match[1]) : '';
    }

    function getSubmitButtons(form) {
        if (!form) return [];
        return Array.from(form.querySelectorAll('button[type="submit"], input[type="submit"]'));
    }

    function getOrCreateSaveStatus(form) {
        if (!form) return null;
        let statusEl = form.querySelector('.fast-media-save-status');
        if (statusEl) return statusEl;

        const submitBtns = getSubmitButtons(form);
        if (!submitBtns.length) return null;

        const primaryBtn = submitBtns[0];
        statusEl = document.createElement('span');
        statusEl.className = 'fast-media-save-status';
        statusEl.style.cssText =
            'display:inline-flex;align-items:center;gap:6px;margin-left:10px;padding:4px 10px;' +
            'border-radius:6px;font-size:12px;font-weight:600;background:#fef3c7;color:#92400e;';
        statusEl.style.display = 'none';
        primaryBtn.insertAdjacentElement('afterend', statusEl);
        return statusEl;
    }

    function startFormTask(form, labelText) {
        if (!form) return;
        const count = (formTasks.get(form) || 0) + 1;
        formTasks.set(form, count);

        getSubmitButtons(form).forEach(function (btn) {
            if (!btn.dataset.fastMediaOriginalDisabled) {
                btn.dataset.fastMediaOriginalDisabled = btn.disabled ? '1' : '0';
            }
            btn.disabled = true;
            btn.style.opacity = '0.6';
            btn.style.cursor = 'not-allowed';
        });

        const statusEl = getOrCreateSaveStatus(form);
        if (statusEl) {
            statusEl.textContent = labelText || 'Fayl tayyorlanmoqda...';
            statusEl.style.display = 'inline-flex';
        }
    }

    function finishFormTask(form) {
        if (!form) return;
        const count = Math.max(0, (formTasks.get(form) || 1) - 1);
        formTasks.set(form, count);

        if (count === 0) {
            getSubmitButtons(form).forEach(function (btn) {
                const wasDisabled = btn.dataset.fastMediaOriginalDisabled === '1';
                btn.disabled = wasDisabled;
                btn.style.opacity = '';
                btn.style.cursor = '';
                delete btn.dataset.fastMediaOriginalDisabled;
            });

            const statusEl = getOrCreateSaveStatus(form);
            if (statusEl) {
                statusEl.style.display = 'none';
                statusEl.textContent = '';
            }
        }
    }

    function getOrCreateFieldUI(input) {
        const container = input.parentElement || input;
        let box = container.querySelector('.fast-media-field-status[data-for="' + input.id + '"]');
        if (!box) {
            box = document.createElement('div');
            box.className = 'fast-media-field-status';
            if (input.id) {
                box.dataset.for = input.id;
            }
            box.style.cssText = 'margin-top:6px;font-size:12px;line-height:1.4;';
            input.insertAdjacentElement('afterend', box);
        }
        return box;
    }

    function setFieldMessage(input, text, type) {
        const box = getOrCreateFieldUI(input);
        const colors = {
            info: 'background:#eff6ff;color:#1e40af;border:1px solid #bfdbfe;',
            success: 'background:#ecfdf5;color:#065f46;border:1px solid #a7f3d0;',
            error: 'background:#fef2f2;color:#991b1b;border:1px solid #fecaca;',
        };
        const style = colors[type] || colors.info;
        box.innerHTML =
            '<div style="padding:6px 10px;border-radius:6px;' + style + '">' + text + '</div>';
    }

    function convertImageToWebP(file) {
        return new Promise(function (resolve, reject) {
            const objectUrl = URL.createObjectURL(file);
            const img = new Image();

            img.onload = function () {
                try {
                    let width = img.naturalWidth || img.width;
                    let height = img.naturalHeight || img.height;

                    if (width > MAX_IMAGE_WIDTH) {
                        height = Math.round(height * (MAX_IMAGE_WIDTH / width));
                        width = MAX_IMAGE_WIDTH;
                    }

                    const canvas = document.createElement('canvas');
                    canvas.width = width;
                    canvas.height = height;

                    const ctx = canvas.getContext('2d');
                    if (!ctx) {
                        URL.revokeObjectURL(objectUrl);
                        reject(new Error('Canvas 2D konteksti mavjud emas.'));
                        return;
                    }

                    ctx.drawImage(img, 0, 0, width, height);
                    canvas.toBlob(
                        function (blob) {
                            URL.revokeObjectURL(objectUrl);
                            if (!blob) {
                                reject(new Error('WebP fayl yaratib bo‘lmadi.'));
                                return;
                            }
                            const baseName = file.name.replace(/\.[^/.]+$/, '') || 'image';
                            const webpFile = new File([blob], baseName + '.webp', {
                                type: 'image/webp',
                                lastModified: Date.now(),
                            });
                            resolve(webpFile);
                        },
                        'image/webp',
                        WEBP_QUALITY
                    );
                } catch (err) {
                    URL.revokeObjectURL(objectUrl);
                    reject(err);
                }
            };

            img.onerror = function () {
                URL.revokeObjectURL(objectUrl);
                reject(new Error('Rasmni o‘qib bo‘lmadi.'));
            };

            img.src = objectUrl;
        });
    }

    async function handleImageInput(input) {
        const file = input.files && input.files[0];
        if (!file) return;

        if (!file.type || !file.type.startsWith('image/') || file.type === 'image/svg+xml') {
            return;
        }

        const form = input.form;
        const originalSize = file.size;
        startFormTask(form, 'Rasm optimallashtirilmoqda...');
        setFieldMessage(input, 'Rasm optimallashtirilmoqda...', 'info');

        try {
            const webpFile = await convertImageToWebP(file);
            const dt = new DataTransfer();
            dt.items.add(webpFile);
            input.files = dt.files;

            setFieldMessage(
                input,
                '✓ WebP tayyor: ' +
                    formatBytes(originalSize) +
                    ' → <strong>' +
                    formatBytes(webpFile.size) +
                    '</strong>',
                'success'
            );
        } catch (err) {
            console.warn('WebP optimizatsiya xatosi:', err);
            setFieldMessage(
                input,
                'Rasmni brauzerda siqib bo‘lmadi, asl fayl yuklanadi.',
                'error'
            );
        } finally {
            finishFormTask(form);
        }
    }

    function getOrCreateHiddenDirectInput(input) {
        const hiddenName = input.name + '__direct_key';
        const form = input.form;
        let hidden = form ? form.querySelector('input[type="hidden"][name="' + hiddenName + '"]') : null;
        if (!hidden) {
            hidden = document.createElement('input');
            hidden.type = 'hidden';
            hidden.name = hiddenName;
            input.insertAdjacentElement('afterend', hidden);
        }
        return hidden;
    }

    function renderProgressBar(input, percent, label) {
        const box = getOrCreateFieldUI(input);
        box.innerHTML =
            '<div style="padding:8px 10px;border-radius:6px;background:#eff6ff;border:1px solid #bfdbfe;color:#1e3a8a;">' +
            '<div style="display:flex;justify-content:space-between;margin-bottom:4px;font-weight:600;">' +
            '<span>' + label + '</span>' +
            '<span>' + percent + '%</span>' +
            '</div>' +
            '<div style="width:100%;height:8px;background:#dbeafe;border-radius:999px;overflow:hidden;">' +
            '<div style="width:' + percent + '%;height:100%;background:#2563eb;transition:width 0.15s ease;"></div>' +
            '</div>' +
            '</div>';
    }

    function uploadFileWithProgress(url, file, onProgress) {
        return new Promise(function (resolve, reject) {
            const xhr = new XMLHttpRequest();
            xhr.open('PUT', url, true);
            xhr.setRequestHeader('Content-Type', 'application/pdf');

            xhr.upload.addEventListener('progress', function (e) {
                if (e.lengthComputable && typeof onProgress === 'function') {
                    const pct = Math.min(100, Math.round((e.loaded / e.total) * 100));
                    onProgress(pct);
                }
            });

            xhr.onload = function () {
                if (xhr.status >= 200 && xhr.status < 300) {
                    resolve();
                } else {
                    reject(new Error('Supabase yuklash xatosi: HTTP ' + xhr.status));
                }
            };

            xhr.onerror = function () {
                reject(new Error('Tarmoq yoki CORS xatosi yuz berdi.'));
            };

            xhr.onabort = function () {
                reject(new Error('Yuklash bekor qilindi.'));
            };

            xhr.send(file);
        });
    }

    async function handlePdfInput(input) {
        const file = input.files && input.files[0];
        if (!file) return;

        const isPdfName = file.name.toLowerCase().endsWith('.pdf');
        if (!isPdfName && file.type !== 'application/pdf') {
            alert('Iltimos, faqat PDF formatidagi fayl tanlang.');
            input.value = '';
            return;
        }

        if (file.size > MAX_PDF_BYTES) {
            const msg =
                'Diqqat! PDF fayl hajmi 25 MB dan katta (' +
                formatBytes(file.size) +
                '). Iltimos, 25 MB dan kichik fayl tanlang.';
            alert(msg);
            setFieldMessage(input, msg, 'error');
            input.value = '';
            const hidden = input.form
                ? input.form.querySelector('input[type="hidden"][name="' + input.name + '__direct_key"]')
                : null;
            if (hidden) hidden.value = '';
            return;
        }

        const presignUrl = input.dataset.presignUrl;
        if (!presignUrl) {
            return;
        }

        const form = input.form;
        const uploadTo = input.dataset.uploadTo || 'documents/';
        startFormTask(form, 'PDF Supabase Storagega yuklanmoqda...');
        renderProgressBar(input, 0, 'Yuklash tayyorlanmoqda...');

        try {
            const res = await fetch(presignUrl, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCsrfToken(form),
                },
                credentials: 'same-origin',
                body: JSON.stringify({
                    filename: file.name,
                    content_type: file.type || 'application/pdf',
                    file_size: file.size,
                    upload_to: uploadTo,
                }),
            });

            const data = await res.json();
            if (!res.ok) {
                throw new Error(data.error || 'Presigned URL olishda xatolik.');
            }

            if (!data.direct_upload) {
                // Lokal muhit (USE_SUPABASE_STORAGE=False): oddiy Django yuklashga qoldiramiz
                const box = getOrCreateFieldUI(input);
                box.innerHTML = '';
                return;
            }

            await uploadFileWithProgress(data.presigned_url, file, function (pct) {
                renderProgressBar(input, pct, 'Supabase Storage’ga yuklanmoqda...');
            });

            const hidden = getOrCreateHiddenDirectInput(input);
            hidden.value = data.object_key;

            // Fayl inputini tozalaymiz: "Save" bosilganda Render serveriga og'ir PDF ketmasin
            input.value = '';

            const linkHtml = data.public_url
                ? ' — <a href="' +
                  data.public_url +
                  '" target="_blank" style="text-decoration:underline;font-weight:600;">Ko‘rish</a>'
                : '';
            setFieldMessage(
                input,
                '✓ PDF to‘g‘ridan-to‘g‘ri Supabase’ga yuklandi (100%): <code>' +
                    data.object_key +
                    '</code>' +
                    linkHtml +
                    '<br><small>Endi "Save" tugmasini bosing — 1 soniyada saqlanadi.</small>',
                'success'
            );
        } catch (err) {
            console.error('Direct PDF upload error:', err);
            const hidden = input.form
                ? input.form.querySelector('input[type="hidden"][name="' + input.name + '__direct_key"]')
                : null;
            if (hidden) hidden.value = '';
            setFieldMessage(input, 'Xatolik: ' + (err.message || 'Yuklab bo‘lmadi.'), 'error');
        } finally {
            finishFormTask(form);
        }
    }

    document.addEventListener('change', function (event) {
        const target = event.target;
        if (!target || target.tagName !== 'INPUT' || target.type !== 'file') {
            return;
        }

        if (target.dataset.directPdf === '1') {
            handlePdfInput(target);
            return;
        }

        const accept = (target.getAttribute('accept') || '').toLowerCase();
        if (accept.includes('image')) {
            handleImageInput(target);
        }
    });
})();
