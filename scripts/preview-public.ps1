# ARCA: expor a web com um túnel HTTPS para testes (não inicia processos; só lembra os passos).
Write-Host "=== ARCA: preview publico ===" -ForegroundColor Cyan
Write-Host ""
Write-Host "1) Infra:  docker compose -f infra\docker-compose.yml up -d" -ForegroundColor Yellow
Write-Host "2) API:    cd apps\api; .\.venv\Scripts\Activate; uvicorn main:app --host 0.0.0.0 --port 8000" -ForegroundColor Yellow
Write-Host "3) Web:    na raiz do repo" -ForegroundColor Yellow
Write-Host "           set INTERNAL_API_URL=http://127.0.0.1:8000" -ForegroundColor DarkGray
Write-Host "           npm run build -w @arca/web" -ForegroundColor DarkGray
Write-Host "           npx --yes next start -p 3000  (a partir de apps\web) ou: npm run start -w @arca/web" -ForegroundColor DarkGray
Write-Host "4) Tunel:  npx -y cloudflared tunnel --url http://127.0.0.1:3000" -ForegroundColor Green
Write-Host "   Abra a URL https gerada no telefone / outro PC." -ForegroundColor Green
Write-Host ""
Write-Host "Opcional (feed em tempo real fora do localhost): segundo tunel em 8000 e" -ForegroundColor Magenta
Write-Host "  apps\web\.env.local -> NEXT_PUBLIC_API_BASE_URL=https://<url-do-tunel-8000>" -ForegroundColor Magenta
Write-Host "  (reconstrua a web apos mudar .env.local)." -ForegroundColor Magenta
Write-Host ""
