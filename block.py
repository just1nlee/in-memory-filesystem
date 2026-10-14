import pickle, logging
from fsconfig import BlockOutOfRange, InvalidOperation


class DiskBlocks:
    def __init__(self, config):
        self.config = config
        self.block = []
        for i in range(0, config.total_num_blocks):
            self.block.insert(i, bytearray(config.block_size))

    def put(self, block_number, block_data):
        logging.debug(
            'DiskBlocks::put: block number ' + str(block_number) + ' len ' + str(len(block_data)) + '\n' + str(block_data.hex()))

        if len(block_data) > self.config.block_size:
            raise BlockOutOfRange('DiskBlocks::put: Block larger than block_size: ' + str(len(block_data)))

        if block_number in range(0, self.config.total_num_blocks):
            putdata = bytearray(block_data.ljust(self.config.block_size, b'\x00'))
            self.block[block_number] = putdata
            return 0
        else:
            raise BlockOutOfRange('DiskBlocks::put: Block out of range: ' + str(block_number))

    def get(self, block_number):
        if block_number in range(0, self.config.total_num_blocks):
            logging.debug('DiskBlocks::get: block number ' + str(block_number) + '\n' + str((self.block[block_number]).hex()))
            return self.block[block_number]

        raise BlockOutOfRange('DiskBlocks::get: Block number larger than total_num_blocks: ' + str(block_number))

    def allocate_data_block(self):
        logging.debug('DiskBlocks::allocate_data_block: ')
        for block_number in range(self.config.data_blocks_offset, self.config.total_num_blocks):
            bitmap_block = self.config.freebitmap_block_offset + (block_number // self.config.block_size)
            block = self.get(bitmap_block)
            byte_bitmap = block[block_number % self.config.block_size]
            if byte_bitmap == 0:
                block[block_number % self.config.block_size] = 1
                self.put(bitmap_block, block)
                logging.debug('DiskBlocks::allocate_data_block: allocated ' + str(block_number))
                return block_number

        raise InvalidOperation('DiskBlocks::allocate_data_block: no free data blocks available')

    def free_data_block(self, block_number):
        logging.debug('DiskBlocks::free_data_block: ' + str(block_number))
        if block_number == 0:
            return
        bitmap_block = self.config.freebitmap_block_offset + (block_number // self.config.block_size)
        block = self.get(bitmap_block)
        block[block_number % self.config.block_size] = 0
        self.put(bitmap_block, block)

    def dump_to_disk(self, filename):
        logging.info("DiskBlocks::dump_to_disk: Dumping pickled blocks to file " + filename)
        file = open(filename, 'wb')
        file_system_constants = "BS_" + str(self.config.block_size) + "_NB_" + str(self.config.total_num_blocks) + "_IS_" + str(self.config.inode_size) \
                                + "_MI_" + str(self.config.max_num_inodes) + "_MF_" + str(self.config.max_filename) + "_IDS_" + str(self.config.inode_number_direntry_size)
        pickle.dump(file_system_constants, file)
        pickle.dump(self.block, file)
        file.close()

    def load_from_dump(self, filename):
        logging.info("DiskBlocks::load_from_dump: Reading blocks from pickled file " + filename)
        file = open(filename, 'rb')
        file_system_constants = "BS_" + str(self.config.block_size) + "_NB_" + str(self.config.total_num_blocks) + "_IS_" + str(self.config.inode_size) \
                                + "_MI_" + str(self.config.max_num_inodes) + "_MF_" + str(self.config.max_filename) + "_IDS_" + str(self.config.inode_number_direntry_size)
        try:
            read_file_system_constants = pickle.load(file)
            if file_system_constants != read_file_system_constants:
                print('DiskBlocks::LoadFromDump Error: File System constants of File :' + read_file_system_constants + ' do not match with current file system constants :' + file_system_constants)
                return -1
            block = pickle.load(file)
            for i in range(0, self.config.total_num_blocks):
                self.put(i, block[i])
            return 0
        except TypeError:
            print("DiskBlocks::LoadFromDump: Error: File not in proper format, encountered type error ")
            return -1
        except EOFError:
            print("DiskBlocks::LoadFromDump: Error: File not in proper format, encountered EOFError error ")
            return -1
        finally:
            file.close()

    def print_blocks(self, tag, min_block, max_block):
        print('#### Raw disk blocks: ' + tag)
        for i in range(min_block, max_block):
            print('Block [' + str(i) + '] : ' + str((self.get(i)).hex()))
