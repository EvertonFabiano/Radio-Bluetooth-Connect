# UV-32 Studio

**Experimental • reconstructed edition 0.2.0 • read-only radio access**

Independent open-source project for connecting a computer to the Baofeng UV-32 via Bluetooth Low Energy (BLE), identifying the radio, reading its raw memory and maintaining channel plans offline.

Projeto independente de código aberto para conectar o computador ao Baofeng UV-32 via Bluetooth Low Energy (BLE), identificar o rádio, ler sua memória bruta e editar planos de canais offline. Não afiliado à Baofeng.

## Português

### Recursos

- Busca de dispositivos BLE e seleção manual do rádio.
- Identificação do modelo `UV32PRO` com verificação de resposta.
- Backup bruto de 33.664 bytes em 265 blocos, com duas leituras de cada bloco, validação de cabeçalho e SHA-256.
- Interface gráfica em português, com andamento e registro de atividade.
- Importação, edição e exportação de planos CSV próprios (exemplo em `examples/canais.csv`).

### Instalação no Windows 11

1. Instale Python 3.11 ou 3.12 de https://www.python.org/downloads/.
2. Extraia a pasta ou clone o repositório.
3. Execute `iniciar.bat` (instala Bleak num ambiente virtual local e abre a interface). É necessária internet na primeira instalação.
4. Ative Bluetooth no rádio e no computador e encerre outros aplicativos que estejam conectados ao rádio.
5. Clique em **Buscar BLE**, selecione o seu rádio e clique em **Identificar**. Se funcionar, use **Ler backup** e escolha uma pasta privada.
6. Para editar CSV, abra a aba **Plano de canais CSV**. A edição não modifica a memória do rádio.

Alternativa no PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

### Limitações e segurança

Esta edição foi reconstruída a partir de registros anteriores. Não é uma cópia da versão original 1.0. O procedimento FF31 reproduz um desafio observado, com resposta esperada fixa; pode falhar em outros rádios ou firmwares. A conexão BLE real desta edição ainda precisa ser testada no equipamento. O aplicativo aborta diante de respostas inesperadas; nenhuma gravação de memória é implementada. O backup é uma concatenação bruta de regiões, não uma imagem CHIRP nem uma ferramenta de restauração. A edição CSV é independente e não representa necessariamente todos os recursos suportados pelo rádio. Não há decodificação dos canais a partir do backup, gravação em lote, zonas, áudio, PTT ou integração com Zello. Não publique backups, capturas de sessão, endereços de dispositivos nem configurações particulares.

### Testes

```powershell
py -3 -m unittest discover -s tests -v
```

Os testes são offline, com respostas simuladas. A reconstrução do backup também foi comparada com um registro privado anterior; o registro não é distribuído. Testes offline não substituem validação em hardware.

## English

Windows 11 / Python 3.11+ experimental BLE utility for the Baofeng UV-32. Run `iniciar.bat`, scan for BLE devices, select your own radio, identify it, and optionally save a raw verified backup. The CSV editor is offline only. This reconstructed version is not the original source and has not been retested on physical hardware. The initialization challenge is replayed from one observed session and may fail on other firmware. No memory write, restoration, decoded radio channels, zones, audio or PTT functionality is provided. Do not publish private backups or logs. Run the offline tests with `python -m unittest discover -s tests -v`.

## Credits and license

Project initiated by Everton Henrique Fabiano, with AI-assisted development. This reconstructed source is original project code; the recorded protocol and memory layout were informed by earlier experiments and the publicly documented CHIRP UV-17Pro family driver ([reference](https://github.com/kk7ds/chirp/blob/master/chirp/drivers/baofeng_uv17Pro.py)). No CHIRP source code or vendor application is bundled. The proposed license for this reconstruction is MIT (see LICENSE); the project owner should confirm it before publishing. Contributions and hardware test reports are welcome. Please redact personal data from reports.
