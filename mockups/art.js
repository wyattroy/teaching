/* One bold illustration per workshop. 200x200, ink outlines, fills use the tile's colors:
   var(--deep) = the tile's strong shade, var(--pop) = a contrasting highlight, white for paper. */
(function () {
  var S = 'stroke="#17171C" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"';
  var A = {};

  A["design-magic-01-name-tag-challenge"] =
    '<line x1="100" y1="22" x2="100" y2="48" ' + S + '/>' +
    '<g transform="rotate(-8 100 110)">' +
    '<rect x="32" y="46" width="136" height="112" rx="14" fill="#fff" ' + S + '/>' +
    '<path d="M32 60 a14 14 0 0 1 14 -14 h108 a14 14 0 0 1 14 14 v20 h-136z" fill="var(--deep)" ' + S + '/>' +
    '<text x="100" y="74" text-anchor="middle" font-family="Arial Black,Arial" font-weight="900" font-size="17" fill="#fff">HELLO</text>' +
    '<path d="M54 122 c10 -22 18 18 30 -4 s16 14 26 -6 s16 18 34 -2" fill="none" ' + S + '/>' +
    '<circle cx="146" cy="140" r="6" fill="var(--pop)" ' + S + '/></g>';

  A["design-magic-11-start-an-airline"] =
    '<path d="M18 150 C60 150 70 120 96 112" fill="none" stroke="#17171C" stroke-width="4" stroke-dasharray="2 10" stroke-linecap="round"/>' +
    '<path d="M70 104 L182 40 L118 160 L104 118 Z" fill="#fff" ' + S + '/>' +
    '<path d="M104 118 L182 40 L92 112 Z" fill="var(--deep)" ' + S + '/>' +
    '<circle cx="132" cy="104" r="11" fill="var(--pop)" ' + S + '/>' +
    '<path d="M126 104 l4 4 l8 -8" fill="none" stroke="#17171C" stroke-width="3" stroke-linecap="round"/>';

  A["design-magic-07-food-chair"] =
    '<circle cx="100" cy="66" r="44" fill="var(--pop)" ' + S + '/>' +
    '<circle cx="100" cy="66" r="15" fill="var(--bg)" ' + S + '/>' +
    '<path d="M78 40 l6 4 M118 36 l-2 7 M130 62 l7 2 M72 84 l6 -3 M114 92 l4 6 M84 58 l-6 -2" ' + S + '/>' +
    '<rect x="54" y="112" width="92" height="20" rx="6" fill="var(--deep)" ' + S + '/>' +
    '<path d="M66 132 l-8 48 M134 132 l8 48 M84 132 l-2 30 M116 132 l2 30" ' + S + '/>';

  A["work-for-yourself-21-fear-dance"] =
    '<circle cx="100" cy="52" r="20" fill="var(--pop)" ' + S + '/>' +
    '<path d="M100 74 L100 128 M100 86 L62 54 M100 86 L140 50 M100 128 L74 172 M100 128 L132 170" fill="none" stroke="#17171C" stroke-width="9" stroke-linecap="round"/>' +
    '<path d="M40 40 q-8 10 0 20 M30 32 q-14 18 0 36 M160 36 q8 10 0 20 M170 28 q14 18 0 36" fill="none" ' + S + '/>' +
    '<path d="M42 172 h20 M140 172 h22" ' + S + '/>';

  A["other-03-how-to-dance-alone"] =
    '<circle cx="100" cy="104" r="76" fill="#fff" fill-opacity=".55" ' + S + ' stroke-dasharray="4 12"/>' +
    '<circle cx="96" cy="62" r="15" fill="var(--deep)" ' + S + '/>' +
    '<path d="M98 78 Q104 106 96 128 M100 92 Q126 76 136 54 M100 92 Q78 104 64 92 M96 128 Q120 140 126 166 M96 128 Q80 148 70 160" fill="none" stroke="#17171C" stroke-width="8" stroke-linecap="round"/>' +
    '<path d="M150 104 v-26 l14 -4 v24" fill="none" ' + S + '/><circle cx="146" cy="106" r="6" fill="var(--pop)" ' + S + '/><circle cx="160" cy="100" r="6" fill="var(--pop)" ' + S + '/>';

  A["design-magic-13-design-a-board-game"] =
    '<path d="M100 22 L168 60 L168 140 L100 178 L32 140 L32 60 Z" fill="#fff" ' + S + '/>' +
    '<path d="M60 76 Q100 50 136 78 T120 136 T70 120" fill="none" stroke="var(--deep)" stroke-width="12" stroke-linecap="round" stroke-dasharray="1 20"/>' +
    '<path d="M86 96 l14 -16 l14 16 l-6 18 h-16z" fill="var(--pop)" ' + S + '/>' +
    '<g transform="rotate(14 150 154)"><rect x="128" y="132" width="44" height="44" rx="9" fill="var(--deep)" ' + S + '/>' +
    '<circle cx="141" cy="145" r="4" fill="#fff"/><circle cx="159" cy="163" r="4" fill="#fff"/><circle cx="150" cy="154" r="4" fill="#fff"/></g>';

  A["info-arch-32-30-bad-ideas"] = (function () {
    var s = "", i = 0;
    for (var r = 0; r < 5; r++) for (var c = 0; c < 6; c++, i++) {
      var x = 22 + c * 27, y = 34 + r * 27;
      if (i === 15) s += '<rect x="' + x + '" y="' + y + '" width="22" height="22" rx="4" fill="var(--pop)" ' + S + '/>';
      else s += '<rect x="' + x + '" y="' + y + '" width="22" height="22" rx="4" fill="#fff" stroke="#17171C" stroke-width="3"/>' +
        (i % 4 === 1 ? '<path d="M' + (x + 6) + ' ' + (y + 6) + ' l10 10 m0 -10 l-10 10" stroke="var(--deep)" stroke-width="3" stroke-linecap="round"/>' : '');
    }
    return s + '<path d="M112 72 l6 12 l13 2 l-9 9 l2 13 l-12 -6 l-12 6 l2 -13 l-9 -9 l13 -2 z" fill="#fff" ' + S + ' transform="translate(-20 4) scale(1.05)"/>';
  })();

  A["mediums-10-find-a-flower"] =
    '<path d="M84 186 Q78 130 92 84" fill="none" stroke="#17171C" stroke-width="6" stroke-linecap="round"/>' +
    '<path d="M86 150 Q56 140 50 116 Q76 116 86 140 M84 124 Q112 112 116 92 Q92 92 86 112" fill="var(--deep)" ' + S + '/>' +
    '<g>' + [0, 72, 144, 216, 288].map(function (a) {
      return '<ellipse cx="92" cy="58" rx="12" ry="22" fill="#fff" transform="rotate(' + a + ' 92 78)" ' + S + '/>';
    }).join("") + '<circle cx="92" cy="78" r="12" fill="var(--pop)" ' + S + '/></g>' +
    '<circle cx="146" cy="128" r="24" fill="#fff" fill-opacity=".6" ' + S + '/><path d="M163 145 l20 20" stroke="#17171C" stroke-width="9" stroke-linecap="round"/>';

  A["info-arch-24-make-a-cup-of-tea"] =
    '<path d="M70 20 q-10 12 0 24 t0 24 M100 14 q-10 12 0 24 t0 24 M130 20 q-10 12 0 24 t0 24" fill="none" stroke="#17171C" stroke-width="4" stroke-linecap="round" opacity=".5"/>' +
    '<path d="M150 104 h12 a20 20 0 0 1 0 40 h-14" fill="none" ' + S + '/>' +
    '<path d="M40 84 h116 v60 a32 32 0 0 1 -32 32 h-52 a32 32 0 0 1 -32 -32 z" fill="var(--deep)" ' + S + '/>' +
    '<path d="M110 84 v34" stroke="#17171C" stroke-width="3"/><rect x="98" y="118" width="24" height="26" rx="3" fill="var(--pop)" ' + S + '/>' +
    '<text x="62" y="134" font-family="Arial Black,Arial" font-weight="900" font-size="22" fill="#fff">1.2.3</text>';

  A["mediums-05-map-vs-territory"] =
    '<path d="M22 46 L74 30 L126 46 L178 30 L178 158 L126 174 L74 158 L22 174 Z" fill="#fff" ' + S + '/>' +
    '<path d="M74 30 V158 M126 46 V174" stroke="#17171C" stroke-width="3" opacity=".4"/>' +
    '<path d="M40 140 Q70 120 82 96 T130 92 T156 62" fill="none" stroke="var(--deep)" stroke-width="6" stroke-dasharray="10 9" stroke-linecap="round"/>' +
    '<path d="M150 44 a14 14 0 0 1 14 14 c0 12 -14 26 -14 26 s-14 -14 -14 -26 a14 14 0 0 1 14 -14z" fill="var(--pop)" ' + S + '/>' +
    '<path d="M34 150 l14 -12 l14 12 v16 h-28z" fill="var(--deep)" ' + S + '/>';

  A["mediums-04-questions-to-debate"] =
    '<path d="M22 40 h96 a12 12 0 0 1 12 12 v50 a12 12 0 0 1 -12 12 h-54 l-22 20 v-20 h-20 a12 12 0 0 1 -12 -12 v-50 a12 12 0 0 1 12 -12z" fill="#fff" ' + S + '/>' +
    '<text x="70" y="98" text-anchor="middle" font-family="Arial Black,Arial" font-weight="900" font-size="50" fill="var(--deep)">?</text>' +
    '<path d="M178 86 h-84 a12 12 0 0 0 -12 12 v46 a12 12 0 0 0 12 12 h46 l22 20 v-20 h16 a12 12 0 0 0 12 -12 v-46 a12 12 0 0 0 -12 -12z" fill="var(--pop)" ' + S + '/>' +
    '<text x="136" y="140" text-anchor="middle" font-family="Arial Black,Arial" font-weight="900" font-size="44" fill="#17171C">!</text>';

  A["info-arch-16-cold-emails"] =
    '<rect x="26" y="56" width="148" height="104" rx="10" fill="#fff" ' + S + '/>' +
    '<path d="M26 66 L100 120 L174 66" fill="none" ' + S + '/>' +
    '<g transform="translate(150 50)" fill="none" stroke="var(--deep)" stroke-width="6" stroke-linecap="round">' +
    '<path d="M0 -26 V26 M-22 -13 L22 13 M-22 13 L22 -13"/><path d="M-6 -20 L0 -14 L6 -20 M-6 20 L0 14 L6 20"/></g>' +
    '<circle cx="150" cy="50" r="7" fill="var(--pop)" ' + S + '/>';

  A["work-for-yourself-04-setting-your-rate"] =
    '<g transform="rotate(-14 100 100)"><path d="M54 52 h86 l36 48 l-36 48 h-86 a10 10 0 0 1 -10 -10 v-76 a10 10 0 0 1 10 -10z" fill="var(--deep)" ' + S + '/>' +
    '<circle cx="148" cy="100" r="9" fill="#fff" ' + S + '/>' +
    '<text x="88" y="122" text-anchor="middle" font-family="Arial Black,Arial" font-weight="900" font-size="62" fill="#fff" stroke="#17171C" stroke-width="3">$</text></g>' +
    '<path d="M30 176 h140" stroke="#17171C" stroke-width="6" stroke-linecap="round"/><circle cx="122" cy="176" r="11" fill="var(--pop)" ' + S + '/>';

  A["info-arch-14-resume-surgery"] =
    '<rect x="44" y="20" width="112" height="152" rx="8" fill="#fff" ' + S + '/>' +
    '<circle cx="72" cy="50" r="12" fill="var(--deep)" ' + S + '/><path d="M94 44 h44 M94 58 h30 M62 86 h76 M62 102 h60 M62 118 h76" stroke="#17171C" stroke-width="5" stroke-linecap="round"/>' +
    '<g transform="rotate(-30 130 150)"><rect x="92" y="134" width="80" height="32" rx="16" fill="var(--pop)" ' + S + '/>' +
    '<rect x="118" y="134" width="28" height="32" fill="#fff" ' + S + '/><circle cx="127" cy="146" r="2.5" fill="#17171C"/><circle cx="137" cy="154" r="2.5" fill="#17171C"/></g>';

  A["info-arch-07-friend-audit"] =
    '<path d="M50 62 q-30 6 -26 54 q22 -6 30 -30 M150 62 q30 6 26 54 q-22 -6 -30 -30" fill="var(--deep)" ' + S + '/>' +
    '<path d="M54 74 q46 -44 92 0 q12 60 -46 92 q-58 -32 -46 -92z" fill="#fff" ' + S + '/>' +
    '<circle cx="80" cy="102" r="7" fill="#17171C"/><circle cx="120" cy="102" r="7" fill="#17171C"/>' +
    '<path d="M88 128 q12 10 24 0" fill="var(--pop)" ' + S + '/><path d="M100 124 v8" ' + S + '/>' +
    '<path d="M150 20 h34 a8 8 0 0 1 8 8 v22 a8 8 0 0 1 -8 8 h-16 l-10 10 v-10 h-8 a8 8 0 0 1 -8 -8 v-22 a8 8 0 0 1 8 -8z" fill="var(--pop)" ' + S + '/>' +
    '<text x="167" y="50" text-anchor="middle" font-family="Arial Black,Arial" font-weight="900" font-size="24" fill="#17171C">?</text>';

  A["design-magic-02-fail-wall"] = (function () {
    var s = '<rect x="16" y="24" width="168" height="152" rx="6" fill="#fff" ' + S + '/>';
    for (var r = 0; r < 5; r++) {
      var y = 24 + r * 30.4;
      s += '<path d="M16 ' + y + ' H184" stroke="#17171C" stroke-width="3" opacity=".25"/>';
      for (var x = (r % 2 ? 44 : 72); x < 184; x += 56) s += '<path d="M' + x + ' ' + y + ' v30.4" stroke="#17171C" stroke-width="3" opacity=".25"/>';
    }
    s += '<rect x="34" y="44" width="46" height="46" fill="var(--pop)" transform="rotate(-8 57 67)" ' + S + '/>' +
      '<rect x="118" y="38" width="46" height="46" fill="var(--deep)" transform="rotate(7 141 61)" ' + S + '/>' +
      '<rect x="74" y="108" width="50" height="50" fill="#fff" transform="rotate(4 99 133)" ' + S + '/>' +
      '<path d="M86 122 l26 24 M112 122 l-26 24" stroke="var(--deep)" stroke-width="6" stroke-linecap="round"/>';
    return s;
  })();

  window.MOCK_ART = function (slug) {
    return '<svg viewBox="0 0 200 200" aria-hidden="true" focusable="false">' + (A[slug] || "") + "</svg>";
  };
})();
