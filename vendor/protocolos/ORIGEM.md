# Cópia dos schemas do Padrão APH (GHDaru/protocolos)

- **O que é**: `padrao/schemas/` e `conformidade/` de `GHDaru/protocolos`, copiados sem
  alteração no commit
  `04eca6d4a267358be2e2a583f8ceef22deb137f5` (2026-08-14), o mesmo que a CI fixava em
  `PROTOCOLOS_REF`.
- **Por quê**: o `protocolos` é privado, e o checkout dele na CI falhava sem credencial. O dono
  autorizou a cópia em 2026-12-05: os schemas com "pode copiar os schemas" (registro
  `dono-aceita-dividas-013`) e a suíte de conformidade com "Pode copiar a suíte" (registro
  `dono-autoriza-copia-suite-013`), em `docs/records/decisoes.jsonl`.
- **Leitura apenas (P1)**: a norma continua sendo a do `GHDaru/protocolos`. Não edite estes
  arquivos aqui. Para subir de versão, copie de novo a partir do commit novo (`git archive <sha>
  padrao/schemas conformidade`), regere `SHA256SUMS` e troque o commit acima, no mesmo PR.
- **Conferência**: a CI confere `SHA256SUMS` antes de usar a cópia e a coloca no mesmo lugar do
  antigo checkout (`../protocolos`, irmão do repositório), então os testes e
  `scripts/check-manifesto.sh` não mudam. Os links de `tools/aph/` (`conformidade`, `padrao`)
  apontam para `/home/user/protocolos`; a CI liga esse caminho à cópia.
