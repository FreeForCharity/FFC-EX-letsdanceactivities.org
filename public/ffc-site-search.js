// Replaces WordPress's search, which needed its server. It reads the list in
// ffc-search-index.json (written by scripts/ld-restore-wp-features.py) and
// shows matches in the theme's own list layout. It follows WordPress's rules:
// an empty search lists everything, common words are skipped, "quoted words"
// stay together, and pages with a match in the title come first.
//
// On the home page it also sends old WordPress addresses (/?s=, /?p=,
// /?page_id=) to the right page.
;(function () {
  var PER_PAGE = 10
  var COMMON_WORDS = (
    'about an are as at be by com for from how in is it of on or that the this to was what ' +
    'when where who will with www'
  ).split(' ')
  var base = new URL('.', document.currentScript.src).href
  var params = new URLSearchParams(location.search)
  var main = document.body.classList.contains('search') && document.getElementById('main')

  function pages() {
    return fetch(base + 'ffc-search-index.json').then(function (answer) {
      if (!answer.ok) throw new Error(answer.status)
      return answer.json()
    })
  }

  if (!main) {
    var id = params.get('p') || params.get('page_id')
    if (params.get('s') !== null) {
      location.replace(base + 'search/index.html?s=' + encodeURIComponent(params.get('s')))
    } else if (id) {
      pages().then(function (list) {
        var found = list.filter(function (page) {
          return String(page.id) === id
        })[0]
        if (found && found.url) location.replace(base + found.url)
      })
    }
    return
  }

  function el(tag, className, text) {
    var node = document.createElement(tag)
    if (className) node.className = className
    if (text) node.textContent = text
    return node
  }

  function link(text, href, className) {
    var node = el('a', className, text)
    node.href = href
    return node
  }

  function plain(text) {
    return text
      .toLowerCase()
      .replace(/[\u2018\u2019]/g, "'")
      .replace(/[\u201c\u201d]/g, '"')
      .replace(/\s+/g, ' ')
      .trim()
  }

  function searchTerms(text) {
    var terms = (text.match(/"[^"]*(?:"|$)|[^\s",+]+/g) || [])
      .map(function (term) {
        return term.charAt(0) === '"' ? term.replace(/"/g, '').trim() : term
      })
      .filter(function (term) {
        return term && !/^[a-z]$/.test(term) && COMMON_WORDS.indexOf(term) === -1
      })
    return terms.length && terms.length < 10 ? terms : text ? [text] : []
  }

  function search(list, query) {
    var sentence = plain(query)
    var terms = searchTerms(sentence)
    function holds(text) {
      return terms.filter(function (term) {
        return text.indexOf(term) !== -1
      }).length
    }
    function rank(title, text) {
      var inTitle = holds(title)
      if (terms.length === 1) return inTitle ? 0 : 1
      if (title.indexOf(sentence) !== -1) return 0
      if (inTitle === terms.length) return 1
      if (inTitle) return 2
      return text.indexOf(sentence) !== -1 ? 3 : 4
    }
    return list
      .map(function (page) {
        var title = plain(page.title)
        var text = plain(page.text)
        var all = holds(title + '\n' + text) === terms.length
        return { page: page, all: all, rank: terms.length ? rank(title, text) : 0 }
      })
      .filter(function (match) {
        return match.all
      })
      .sort(function (a, b) {
        return (
          a.rank - b.rank ||
          (Date.parse(b.page.date) || 0) - (Date.parse(a.page.date) || 0) ||
          b.page.id - a.page.id
        )
      })
      .map(function (match) {
        return match.page
      })
  }

  function article(page) {
    var href = base + page.url
    var box = el('article', 'post-format format- hentry clearfix')
    if (page.img) {
      var figure = el('figure', 'post-featured-image')
      var imageLink = link('', href)
      var image = el('img', 'attachment-post-thumbnail size-post-thumbnail wp-post-image')
      image.src = base + page.img
      image.alt = ''
      image.loading = 'lazy'
      imageLink.setAttribute('aria-label', page.title)
      imageLink.appendChild(image)
      figure.appendChild(imageLink)
      box.appendChild(figure)
    }
    var header = el('header', 'entry-header')
    var title = el('h2', 'entry-title')
    title.appendChild(link(page.title, href))
    header.appendChild(title)
    if (page.date) {
      var meta = el('div', 'entry-meta')
      var author = el('span', 'author vcard', 'Author :')
      author.appendChild(link('Hollis Taylor', base + 'author/hollis-taylor/index.html'))
      var date = el('span', 'posted-on', 'Date  :')
      date.appendChild(link(' ' + page.date + ' ', href))
      meta.appendChild(author)
      meta.appendChild(document.createTextNode(' '))
      meta.appendChild(date)
      header.appendChild(meta)
    }
    box.appendChild(header)
    var content = el('div', 'entry-content')
    var words = page.text.split(' ')
    content.appendChild(el('p', '', words.slice(0, 65).join(' ') + (words.length > 65 ? '…' : '')))
    box.appendChild(content)
    var footer = el('footer', 'entry-footer')
    if (page.cats && page.cats.length) {
      var cats = el('span', 'cat-links', 'Category : ')
      page.cats.forEach(function (cat, place) {
        if (place) cats.appendChild(document.createTextNode(', '))
        cats.appendChild(link(cat[1], base + cat[0] + 'index.html'))
      })
      footer.appendChild(cats)
    }
    footer.appendChild(link('Read More', href, 'more-link'))
    box.appendChild(footer)
    return box
  }

  function pager(query, number, total) {
    var list = el('ul', 'default-wp-page clearfix')
    function side(className, text, target) {
      var item = el('li', className)
      if (target)
        item.appendChild(link(text, '?s=' + encodeURIComponent(query) + '&paged=' + target))
      list.appendChild(item)
    }
    side('previous', '« Previous Page', number < total && number + 1)
    side('next', 'Next Page »', number > 1 && number - 1)
    return list
  }

  function show(found, query) {
    var total = Math.max(1, Math.ceil(found.length / PER_PAGE))
    var number = Math.min(Math.max(1, parseInt(params.get('paged'), 10) || 1), total)
    found.slice((number - 1) * PER_PAGE, number * PER_PAGE).forEach(function (page) {
      main.appendChild(article(page))
    })
    if (total > 1) main.insertAdjacentElement('afterend', pager(query, number, total))
    if (found.length) return
    main.appendChild(el('h2', 'entry-title', 'No Posts Found.'))
  }

  var query = (params.get('s') || '').trim()
  Array.prototype.forEach.call(document.querySelectorAll('input[name="s"]'), function (box) {
    box.value = query
  })
  if (query) document.querySelector('h1.page-title').textContent = 'Search Results for: ' + query
  pages()
    .then(function (list) {
      show(search(list, query), query)
    })
    .catch(function () {
      main.appendChild(
        el('p', '', 'The search did not load. Please try again, or use the menu above.')
      )
    })
})()
