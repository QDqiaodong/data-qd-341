from pathlib import Path
from tempfile import TemporaryDirectory

from config_layers import ConfigLayers, InvalidLayer


def main():
    with TemporaryDirectory() as work:
        defaults = Path(work) / 'defaults.json'
        site = Path(work) / 'site.json'
        defaults.write_text('{"upstream":{"port":8080,"timeout":15},"legacy":true}')
        site.write_text('{"upstream":{"timeout":4},"legacy":null}')
        publisher = ConfigLayers([('defaults', defaults), ('site', site)])
        publisher.refresh()
        generation, config, origins = publisher.snapshot()
        print(f'generation={generation} upstream={config["upstream"]} '
              f'timeout_from={origins[("upstream", "timeout")]} legacy={"legacy" in config}')
        site.write_text('{"upstream":')
        try:
            publisher.refresh()
        except InvalidLayer:
            print(f'invalid layer rejected; active generation={publisher.snapshot()[0]}')


if __name__ == '__main__':
    main()
