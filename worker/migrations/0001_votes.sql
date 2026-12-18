-- Eine Zeile pro Gerät und Lokal: neue Stimme überschreibt die alte
CREATE TABLE IF NOT EXISTS votes (
  device  TEXT NOT NULL,
  place   TEXT NOT NULL,
  score   INTEGER NOT NULL CHECK (score BETWEEN 1 AND 5),
  updated TEXT NOT NULL,
  PRIMARY KEY (device, place)
);
