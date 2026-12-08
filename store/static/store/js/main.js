/**
 * iCaseHub - Main Frontend JavaScript
 * Handles responsive menu, quantity counters, and UI helpers
 */

document.addEventListener('DOMContentLoaded', function() {
  // 1. Mobile Menu Toggle
  const mobileToggle = document.getElementById('mobileMenuToggle');
  const mobileDrawer = document.getElementById('mobileDrawer');
  
  if (mobileToggle && mobileDrawer) {
    mobileToggle.addEventListener('click', function() {
      mobileDrawer.classList.toggle('open');
      const isOpen = mobileDrawer.classList.contains('open');
      mobileToggle.setAttribute('aria-expanded', isOpen);
    });

    document.addEventListener('keydown', function(event) {
      if (event.key === 'Escape' && mobileDrawer.classList.contains('open')) {
        mobileDrawer.classList.remove('open');
        mobileToggle.setAttribute('aria-expanded', 'false');
        mobileToggle.focus();
      }
    });
  }

  const checkoutForm = document.getElementById('checkoutForm');
  if (checkoutForm) {
    const paymentChoices = Array.from(
      checkoutForm.querySelectorAll('input[name="payment_method"]')
    );
    const paymentOptionLabels = Array.from(
      checkoutForm.querySelectorAll('[data-payment-choice]')
    );
    const upiCheckoutPanel = document.getElementById('upiCheckoutPanel');
    const upiChoices = Array.from(
      checkoutForm.querySelectorAll('input[name="upi_app"]')
    );
    const upiOptionLabels = Array.from(
      checkoutForm.querySelectorAll('[data-upi-choice]')
    );
    const upiDemoNotice = document.getElementById('upiDemoNotice');
    const placeOrderButtonLabel = document.getElementById('placeOrderButtonLabel');

    function updateCheckoutPayment() {
      const onlineSelected = paymentChoices.some(function(choice) {
        return choice.checked && choice.value === 'ONLINE';
      });

      paymentOptionLabels.forEach(function(label) {
        const input = label.querySelector('input[name="payment_method"]');
        label.classList.toggle('is-selected', Boolean(input && input.checked));
      });

      if (upiCheckoutPanel) {
        upiCheckoutPanel.hidden = !onlineSelected;
      }
      if (placeOrderButtonLabel) {
        placeOrderButtonLabel.textContent = onlineSelected
          ? 'Pay Now ₹' + placeOrderButtonLabel.dataset.total
          : 'Place Order (₹' + placeOrderButtonLabel.dataset.total + ')';
      }
    }

    paymentChoices.forEach(function(choice) {
      choice.addEventListener('change', updateCheckoutPayment);
    });

    upiChoices.forEach(function(choice) {
      choice.addEventListener('change', function() {
        upiOptionLabels.forEach(function(label) {
          const input = label.querySelector('input[name="upi_app"]');
          label.classList.toggle('is-selected', Boolean(input && input.checked));
        });
        if (upiDemoNotice) {
          const appName = choice.value === 'gpay'
            ? 'Google Pay'
            : choice.value === 'phonepe' ? 'PhonePe' : 'Amazon Pay';
          upiDemoNotice.textContent = appName +
            ' selected. This checkout preview will not open a payment app or process a UPI payment.';
        }
      });
    });

    updateCheckoutPayment();
  }

  // Account menu: support pointer, keyboard, and touch interactions.
  const accountDropdown = document.getElementById('accountDropdown');
  const accountMenuButton = document.getElementById('accountMenuBtn');

  if (accountDropdown && accountMenuButton) {
    function closeAccountMenu(returnFocus) {
      accountDropdown.classList.remove('is-open');
      accountMenuButton.setAttribute('aria-expanded', 'false');
      if (returnFocus) {
        accountMenuButton.focus();
      }
    }

    accountMenuButton.addEventListener('click', function() {
      const isOpen = accountDropdown.classList.toggle('is-open');
      accountMenuButton.setAttribute('aria-expanded', String(isOpen));
    });

    document.addEventListener('click', function(event) {
      if (!accountDropdown.contains(event.target)) {
        closeAccountMenu(false);
      }
    });

    document.addEventListener('keydown', function(event) {
      if (event.key === 'Escape' && accountDropdown.classList.contains('is-open')) {
        closeAccountMenu(true);
      }
    });
  }

  // 2. Auto-dismiss Alert Messages after 5 seconds
  const alerts = document.querySelectorAll('.alert');
  alerts.forEach(function(alert) {
    setTimeout(function() {
      alert.style.transition = 'opacity 0.5s ease, transform 0.5s ease';
      alert.style.opacity = '0';
      alert.style.transform = 'translateY(-10px)';
      setTimeout(function() {
        if (alert.parentNode) {
          alert.parentNode.removeChild(alert);
        }
      }, 500);
    }, 5000);
  });

  // 3. Product Detail & Cart Quantity Adjuster
  document.querySelectorAll('.qty-control-group').forEach(function(group) {
    const decBtn = group.querySelector('.qty-btn-minus');
    const incBtn = group.querySelector('.qty-btn-plus');
    const input = group.querySelector('.qty-input');

    if (decBtn && incBtn && input) {
      decBtn.addEventListener('click', function() {
        let val = parseInt(input.value) || 1;
        if (val > 1) {
          input.value = val - 1;
          // If in cart form, auto submit if data-auto-submit is set
          if (input.dataset.autoSubmit === 'true') {
            input.closest('form').submit();
          }
        }
      });

      incBtn.addEventListener('click', function() {
        let val = parseInt(input.value) || 1;
        const max = parseInt(input.getAttribute('max')) || 99;
        if (val < max) {
          input.value = val + 1;
          // If in cart form, auto submit if data-auto-submit is set
          if (input.dataset.autoSubmit === 'true') {
            input.closest('form').submit();
          }
        }
      });
    }
  });

  // Product image gallery and animated zoom viewer
  document.querySelectorAll('.detail-gallery').forEach(function(gallery) {
    const sources = Array.from(
      gallery.querySelectorAll('[data-gallery-source]')
    ).map(function(image) {
      return { src: image.src, alt: image.alt, image: image };
    });
    const mainImage = gallery.querySelector('#mainProductImg');
    const openButton = gallery.querySelector('[data-gallery-open]');
    const hoverZoomArea = gallery.querySelector('[data-hover-zoom]');
    const hoverZoomSelection = gallery.querySelector('[data-hover-zoom-selection]');
    const hoverZoomPanel = gallery.querySelector('[data-hover-zoom-panel]');
    const galleryStage = gallery.querySelector('.detail-gallery-stage');
    const lightbox = gallery.querySelector('[data-product-lightbox]');
    const lightboxImage = gallery.querySelector('[data-lightbox-image]');
    const counter = gallery.querySelector('[data-gallery-counter]');
    const previousButton = gallery.querySelector('[data-gallery-prev]');
    const nextButton = gallery.querySelector('[data-gallery-next]');
    const thumbnails = Array.from(
      gallery.querySelectorAll('[data-gallery-index]')
    );
    let activeIndex = 0;
    let imageChangeTimer;
    let zoomAnimation;
    let zoomTransitionImage;

    if (!mainImage || !openButton || !lightbox || !lightboxImage || !sources.length) {
      return;
    }

    if (sources.length < 2) {
      previousButton.hidden = true;
      nextButton.hidden = true;
    }

    if (
      hoverZoomArea &&
      hoverZoomSelection &&
      hoverZoomPanel &&
      galleryStage &&
      window.matchMedia('(hover: hover) and (pointer: fine) and (min-width: 901px)').matches
    ) {
      const zoomFactor = 2;

      function updateHoverZoom(event) {
        const imageBounds = mainImage.getBoundingClientRect();
        const areaBounds = hoverZoomArea.getBoundingClientRect();
        if (!imageBounds.width || !imageBounds.height) {
          return;
        }

        const pointerX = event.clientX - imageBounds.left;
        const pointerY = event.clientY - imageBounds.top;
        const insideImage = pointerX >= 0 && pointerX <= imageBounds.width &&
          pointerY >= 0 && pointerY <= imageBounds.height;

        if (!insideImage) {
          galleryStage.classList.remove('is-zoom-active');
          return;
        }

        galleryStage.classList.add('is-zoom-active');
        const panelBounds = hoverZoomPanel.getBoundingClientRect();
        const selectionWidth = Math.min(panelBounds.width / zoomFactor, imageBounds.width);
        const selectionHeight = Math.min(panelBounds.height / zoomFactor, imageBounds.height);
        const imageX = Math.max(
          selectionWidth / 2,
          Math.min(imageBounds.width - selectionWidth / 2, pointerX)
        );
        const imageY = Math.max(
          selectionHeight / 2,
          Math.min(imageBounds.height - selectionHeight / 2, pointerY)
        );
        const selectionLeft = imageBounds.left - areaBounds.left + imageX - selectionWidth / 2;
        const selectionTop = imageBounds.top - areaBounds.top + imageY - selectionHeight / 2;
        const selectionCenterX = imageX;
        const selectionCenterY = imageY;

        hoverZoomSelection.style.width = selectionWidth + 'px';
        hoverZoomSelection.style.height = selectionHeight + 'px';
        hoverZoomSelection.style.left = selectionLeft + 'px';
        hoverZoomSelection.style.top = selectionTop + 'px';

        const zoomedWidth = imageBounds.width * zoomFactor;
        const zoomedHeight = imageBounds.height * zoomFactor;
        const panelCenterX = panelBounds.width / 2;
        const panelCenterY = panelBounds.height / 2;
        hoverZoomPanel.style.backgroundImage = 'url("' + mainImage.currentSrc + '")';
        hoverZoomPanel.style.backgroundSize = zoomedWidth + 'px ' + zoomedHeight + 'px';
        hoverZoomPanel.style.backgroundPosition =
          (panelCenterX - selectionCenterX * zoomFactor) + 'px ' +
          (panelCenterY - selectionCenterY * zoomFactor) + 'px';
      }

      hoverZoomArea.addEventListener('pointerenter', function(event) {
        if (event.pointerType !== 'mouse') {
          return;
        }

        updateHoverZoom(event);
      });

      hoverZoomArea.addEventListener('pointermove', function(event) {
        if (event.pointerType === 'mouse') {
          updateHoverZoom(event);
        }
      });

      hoverZoomArea.addEventListener('pointerleave', function(event) {
        if (event.pointerType !== 'mouse') {
          return;
        }

        galleryStage.classList.remove('is-zoom-active');
      });
    }

    function showImage(index) {
      activeIndex = (index + sources.length) % sources.length;
      const selectedImage = sources[activeIndex];
      mainImage.classList.add('is-changing');
      lightboxImage.classList.add('is-changing');
      window.clearTimeout(imageChangeTimer);
      imageChangeTimer = window.setTimeout(function() {
        mainImage.src = selectedImage.src;
        mainImage.alt = selectedImage.alt;
        lightboxImage.src = selectedImage.src;
        lightboxImage.alt = selectedImage.alt;
        if (counter) {
          counter.textContent = (activeIndex + 1) + ' / ' + sources.length;
        }
        thumbnails.forEach(function(thumbnail, thumbnailIndex) {
          const isActive = thumbnailIndex === activeIndex;
          thumbnail.classList.toggle('is-active', isActive);
          thumbnail.setAttribute('aria-pressed', String(isActive));
        });
        mainImage.classList.remove('is-changing');
        lightboxImage.classList.remove('is-changing');
      }, 100);
    }

    function showZoomedImage() {
      const selectedImage = sources[activeIndex];
      const sourceRect = mainImage.getBoundingClientRect();

      window.clearTimeout(imageChangeTimer);
      mainImage.src = selectedImage.src;
      mainImage.alt = selectedImage.alt;
      mainImage.classList.remove('is-changing');
      lightboxImage.src = selectedImage.src;
      lightboxImage.alt = selectedImage.alt;
      lightboxImage.classList.add('is-zooming');
      if (counter) {
        counter.textContent = (activeIndex + 1) + ' / ' + sources.length;
      }

      lightbox.showModal();
      gallery.querySelector('[data-gallery-close]').focus();

      if (!selectedImage.image.naturalWidth || !selectedImage.image.naturalHeight) {
        lightboxImage.classList.remove('is-zooming');
        return;
      }

      const targetRect = lightboxImage.getBoundingClientRect();
      const imageRatio = selectedImage.image.naturalWidth / selectedImage.image.naturalHeight;
      const targetWidth = Math.min(targetRect.width, targetRect.height * imageRatio);
      const targetHeight = targetWidth / imageRatio;
      const targetLeft = targetRect.left + (targetRect.width - targetWidth) / 2;
      const targetTop = targetRect.top + (targetRect.height - targetHeight) / 2;
      const movingImage = mainImage.cloneNode(false);
      const duration = window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 1 : 760;

      movingImage.classList.add('product-lightbox-zoom-image');
      movingImage.classList.remove('detail-main-img');
      movingImage.removeAttribute('id');
      movingImage.setAttribute('aria-hidden', 'true');
      movingImage.tabIndex = -1;
      movingImage.src = selectedImage.src;
      movingImage.alt = '';
      movingImage.style.left = sourceRect.left + 'px';
      movingImage.style.top = sourceRect.top + 'px';
      movingImage.style.width = sourceRect.width + 'px';
      movingImage.style.height = sourceRect.height + 'px';
      lightbox.appendChild(movingImage);
      zoomTransitionImage = movingImage;

      zoomAnimation = movingImage.animate(
        [
          {
            left: sourceRect.left + 'px',
            top: sourceRect.top + 'px',
            width: sourceRect.width + 'px',
            height: sourceRect.height + 'px'
          },
          {
            left: targetLeft + 'px',
            top: targetTop + 'px',
            width: targetWidth + 'px',
            height: targetHeight + 'px'
          }
        ],
        {
          duration: duration,
          easing: 'cubic-bezier(0.16, 1, 0.3, 1)',
          fill: 'forwards'
        }
      );

      function finishZoom() {
        if (zoomTransitionImage === movingImage) {
          movingImage.remove();
          zoomTransitionImage = null;
          zoomAnimation = null;
          lightboxImage.classList.remove('is-zooming');
        }
      }

      zoomAnimation.onfinish = finishZoom;
      zoomAnimation.oncancel = finishZoom;
    }

    openButton.addEventListener('click', function() {
      showZoomedImage();
    });

    thumbnails.forEach(function(thumbnail) {
      thumbnail.addEventListener('click', function() {
        showImage(Number(thumbnail.dataset.galleryIndex));
      });
    });

    previousButton.addEventListener('click', function() {
      showImage(activeIndex - 1);
    });

    nextButton.addEventListener('click', function() {
      showImage(activeIndex + 1);
    });

    gallery.querySelector('[data-gallery-close]').addEventListener('click', function() {
      lightbox.close();
    });

    lightbox.addEventListener('click', function(event) {
      if (event.target === lightbox) {
        lightbox.close();
      }
    });

    lightbox.addEventListener('close', function() {
      if (zoomAnimation) {
        zoomAnimation.cancel();
      }
      if (zoomTransitionImage) {
        zoomTransitionImage.remove();
        zoomTransitionImage = null;
      }
      lightboxImage.classList.remove('is-zooming');
      openButton.focus();
    });

    lightbox.addEventListener('keydown', function(event) {
      if (event.key === 'Escape') {
        event.preventDefault();
        lightbox.close();
      } else if (event.key === 'ArrowLeft' && sources.length > 1) {
        event.preventDefault();
        showImage(activeIndex - 1);
      } else if (event.key === 'ArrowRight' && sources.length > 1) {
        event.preventDefault();
        showImage(activeIndex + 1);
      }
    });
  });
});

// Helper function to dismiss alert manually
function dismissAlert(button) {
  const alert = button.closest('.alert');
  if (alert) {
    alert.style.transition = 'opacity 0.3s ease';
    alert.style.opacity = '0';
    setTimeout(function() {
      alert.remove();
    }, 300);
  }
}
