// The WordPress server that received these forms is gone. Sending opens the
// visitor's own email app with the answers filled in, addressed to the charity,
// and a panel says what is left to do.
//
// A form opts in with data-ffc-to, data-ffc-subject and data-ffc-thing. Every
// field with a data-ffc-label goes into the message under that label.
;(function () {
  function make(tag, text, css) {
    var el = document.createElement(tag)
    if (text) el.textContent = text
    if (css) el.style.cssText = css
    return el
  }

  function fieldsOf(form) {
    return Array.prototype.slice.call(form.querySelectorAll('[data-ffc-label]'))
  }

  function valueOf(field) {
    var value = field.value.trim()
    var day = field.type === 'date' && value.match(/^(\d{4})-(\d\d)-(\d\d)$/)
    return day ? day[2] + '/' + day[3] + '/' + day[1] : value
  }

  function problemWith(field) {
    var value = field.value.trim()
    if (field.validity && field.validity.badInput) return 'Please enter a valid date!'
    if (field.required && !value) return 'This is a required field.'
    if (field.type === 'email' && value && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value))
      return 'Please enter a valid email address!'
    return ''
  }

  function clearError(field) {
    var note = document.getElementById(field.id + '-ffc-error')
    if (note) note.remove()
    field.removeAttribute('aria-describedby')
    field.removeAttribute('aria-invalid')
  }

  function showError(field, text) {
    clearError(field)
    var note = make(
      'span',
      text,
      'display:block;margin:4px 0 0;color:#c02b0a;font-size:14px;font-weight:400;line-height:1.4'
    )
    note.id = field.id + '-ffc-error'
    field.insertAdjacentElement('afterend', note)
    field.setAttribute('aria-describedby', note.id)
    field.setAttribute('aria-invalid', 'true')
  }

  function copyText(text, done) {
    function fallback() {
      var area = make('textarea', '', 'position:fixed;top:0;opacity:0')
      area.value = text
      document.body.appendChild(area)
      area.select()
      var ok = document.execCommand('copy')
      area.remove()
      done(ok)
    }
    if (!navigator.clipboard) return fallback()
    navigator.clipboard.writeText(text).then(function () {
      done(true)
    }, fallback)
  }

  function closePanel(form) {
    if (form.ffcPanel) form.ffcPanel.remove()
    form.ffcPanel = null
  }

  function button(text) {
    var el = make(
      'button',
      text,
      'display:inline-block;width:auto;height:auto;margin:10px 10px 0 0;padding:8px 16px;border:1px solid #222;border-radius:4px;' +
        'background:#fff;color:#222;font:inherit;font-weight:600;line-height:1.4;text-transform:none;cursor:pointer'
    )
    el.type = 'button'
    return el
  }

  function showPanel(form, message) {
    closePanel(form)
    // The bar at the top of the page has no room under its form.
    var floating = !!form.closest('.mctb')
    var box = make(
      'div',
      '',
      'clear:both;box-sizing:border-box;padding:16px 18px;border-left:4px solid #222;background:#f4f4f4;color:#222;' +
        'font-size:16px;line-height:1.6;text-align:left;outline:none;overflow-wrap:anywhere;' +
        (floating
          ? 'position:fixed;z-index:100001;top:' +
            (form.getBoundingClientRect().bottom + 14) +
            'px;left:12px;right:12px;max-width:560px;margin:0 auto;box-shadow:0 4px 18px rgba(0,0,0,.3)'
          : 'margin:18px 0')
    )
    box.setAttribute('role', 'status')
    box.tabIndex = -1
    box.appendChild(make('strong', 'One step left', 'display:block;font-size:1.1em'))
    box.appendChild(
      make(
        'span',
        'Your email app should open with your ' +
          message.thing +
          ' filled in. Press send there. If nothing opens, copy it and email it to ' +
          message.to +
          '.'
      )
    )
    var row = make('div')
    var open = button('Open my email app')
    open.addEventListener('click', function () {
      openEmailApp(message)
    })
    var copy = button('Copy the ' + message.thing)
    copy.addEventListener('click', function () {
      copyText(
        'To: ' + message.to + '\nSubject: ' + message.subject + '\n\n' + message.lines.join('\n'),
        function (ok) {
          copy.textContent = ok ? 'Copied' : 'Copying did not work'
        }
      )
    })
    row.appendChild(open)
    row.appendChild(copy)
    if (floating) {
      var close = button('Close')
      close.addEventListener('click', function () {
        closePanel(form)
      })
      row.appendChild(close)
    }
    box.appendChild(row)
    if (floating) document.body.appendChild(box)
    else form.insertAdjacentElement('afterend', box)
    form.ffcPanel = box
    box.focus({ preventScroll: true })
    if (!floating) box.scrollIntoView({ block: 'center' })
  }

  function messageFrom(form) {
    var message = {
      to: form.getAttribute('data-ffc-to'),
      subject: form.getAttribute('data-ffc-subject'),
      thing: form.getAttribute('data-ffc-thing'),
      lines: fieldsOf(form)
        .filter(valueOf)
        .map(function (field) {
          var gap = field.tagName === 'TEXTAREA' ? ':\n' : ': '
          return field.getAttribute('data-ffc-label') + gap + valueOf(field)
        }),
    }
    return message
  }

  function openEmailApp(message) {
    var address = message.to.split('@').map(encodeURIComponent).join('@')
    var body = message.lines.join('\n').replace(/\r?\n/g, '\r\n')
    window.location.href =
      'mailto:' +
      address +
      '?subject=' +
      encodeURIComponent(message.subject) +
      '&body=' +
      encodeURIComponent(body)
  }

  function start() {
    Array.prototype.forEach.call(document.querySelectorAll('form[data-ffc-to]'), function (form) {
      form.noValidate = true
      form.addEventListener('input', function (e) {
        closePanel(form)
        if (e.target.id) clearError(e.target)
      })
    })
  }

  // Capture on window, so the old plugin scripts never see the submit.
  window.addEventListener(
    'submit',
    function (e) {
      var form = e.target
      if (!form.hasAttribute || !form.hasAttribute('data-ffc-to')) return
      e.preventDefault()
      e.stopImmediatePropagation()
      closePanel(form)
      var wrong = fieldsOf(form).filter(function (field) {
        clearError(field)
        return problemWith(field)
      })
      // The bar has no room for a line under its one field, so the browser's own bubble says it.
      if (wrong.length && form.closest('.mctb')) return form.reportValidity()
      if (wrong.length) {
        wrong.forEach(function (field) {
          showError(field, problemWith(field))
        })
        wrong[0].focus({ preventScroll: true })
        wrong[0].scrollIntoView({ block: 'center' })
        return
      }
      var message = messageFrom(form)
      openEmailApp(message)
      showPanel(form, message)
    },
    true
  )

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start)
  else start()
})()
